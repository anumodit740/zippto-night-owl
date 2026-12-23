"""Ask-the-Data orchestration.

LLM mode (ANTHROPIC_API_KEY or an `ant auth login` profile available):
   question -> Claude writes ONE read-only SQL query against the semantic catalog (structured output)
            -> guard.validate -> sandboxed DuckDB -> (one repair attempt on error)
            -> Claude explains ONLY the returned table -> grounding check of every number.
OFFLINE mode (no credentials, SDK unavailable or API error): vetted intent library.
What-if questions about the delivery fee are routed to the deterministic simulator and
labelled HYPOTHETICAL. When a query fails, the assistant says so and shows no numbers.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field

import pandas as pd

from ai_assistant import offline
from ai_assistant.catalog import EXAMPLES, SCHEMA
from ai_assistant.engine import run_query
from ai_assistant.guard import UnsafeSQL, validate

DEFAULT_MODEL = "claude-opus-5-5"

SQL_SCHEMA = {
    "type": "object",
    "properties": {
        "sql": {"type": "string", "description": "One DuckDB SELECT query, or empty string if unanswerable"},
        "chart_type": {"type": "string", "enum": ["bar", "line", "table"]},
        "x": {"type": "string"}, "y": {"type": "string"},
        "assumptions": {"type": "string"},
        "is_fee_what_if": {"type": "boolean"},
        "fee_inr": {"type": "number"},
    },
    "required": ["sql", "chart_type", "x", "y", "assumptions", "is_fee_what_if", "fee_inr"],
    "additionalProperties": False,
}
EXPLAIN_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"}, "caveats": {"type": "string"}},
    "required": ["answer", "caveats"], "additionalProperties": False,
}

SYSTEM = ("You are the analytics assistant of Zippto, a 10-minute grocery app. You translate business questions "
          "into ONE read-only DuckDB SELECT query over the catalog below. Use only listed tables and columns. "
          "Never write DDL/DML, never read files. If the question cannot be answered from these tables, return "
          "an empty sql and say why in assumptions. If the user asks what happens when the delivery fee changes, "
          "set is_fee_what_if=true and fee_inr to the fee they name (0 for free).\n" + SCHEMA +
          "\nEXAMPLES\n" + "\n".join(f"Q: {q}\nSQL: {s}" for q, s in EXAMPLES))


@dataclass
class Answer:
    question: str
    mode: str                      # "LLM", "OFFLINE", "SIMULATION"
    sql: str | None = None
    data: pd.DataFrame | None = None
    text: str = ""
    caveats: str = ""
    chart: dict | None = None
    warnings: list = field(default_factory=list)
    error: str | None = None


# ----------------------------------------------------------------------------- LLM client
try:  # local development: read ANTHROPIC_API_KEY from a git-ignored .env (Streamlit Cloud uses Secrets instead)
    from pathlib import Path as _P

    from dotenv import load_dotenv
    load_dotenv(_P(__file__).resolve().parents[1] / ".env", override=False)
except ImportError:
    pass


def llm_available() -> bool:
    if os.environ.get("ZIPPTO_FORCE_OFFLINE") == "1":
        return False
    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        return False
    try:
        import anthropic  # noqa: F401
        return True
    except Exception:
        return False


def _call_claude(system: str, user: str, schema: dict) -> dict:
    import anthropic
    client = anthropic.Anthropic()
    resp = client.beta.messages.create(
        model=os.environ.get("ZIPPTO_LLM_MODEL", DEFAULT_MODEL),
        max_tokens=4000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=system,
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": schema}},
        messages=[{"role": "user", "content": user}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError("the model declined this request")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("the model response was truncated")
    text = next(b.text for b in resp.content if b.type == "text")
    return json.loads(text)


# ----------------------------------------------------------------------------- helpers
_NUM = re.compile(r"-?\d[\d,]*\.?\d*")


def grounding_check(text: str, df: pd.DataFrame) -> list[str]:
    """Flag numbers in the explanation that do not appear (to rounding) in the result table."""
    vals = []
    for c in df.columns:
        if pd.api.types.is_numeric_dtype(df[c]):
            vals += [float(v) for v in df[c].dropna().tolist()]
    bad = []
    for tok in _NUM.findall(text):
        try:
            x = float(tok.replace(",", ""))
        except ValueError:
            continue
        if abs(x) < 10 or not vals:   # small numbers (week numbers, '2 or more') are not checked
            continue
        ok = any(abs(x - v) <= max(1.0, 0.006 * abs(v)) or abs(x - 100 * v) <= 0.6 or
                 (v != 0 and abs(x - round(v)) <= 1) for v in vals)
        if not ok:
            bad.append(tok)
    return bad


def _simulate(question: str, fee: float | None) -> Answer:
    from src.bonus.whatif import Scenario, simulate, baseline_inputs
    from ai_assistant.engine import DATA
    fee = 25.0 if fee is None else float(fee)
    econ = pd.read_parquet(DATA / "orders.parquet")
    users = pd.read_parquet(DATA / "experiment_users.parquet")[["customer_id", "experiment_group", "city"]]
    base = baseline_inputs(econ, users)
    cur = simulate(Scenario(), base).set_index("city")
    rows = []
    for basis in ["steady", "full"]:
        r = simulate(Scenario(fee=fee, share_free=0.0 if fee > 0 else 1.0, lift_basis=basis), base).set_index("city")
        rows.append(dict(scenario=f"All users pay INR {fee:g} ({'steady-state' if basis == 'steady' else 'full-window'} demand response)",
                         night_orders_8wk=round(r.loc["TOTAL", "night_orders"]), night_cm_8wk=round(r.loc["TOTAL", "cm"]),
                         cm_per_order=round(r.loc["TOTAL", "cm_per_order"], 2)))
    rows.insert(0, dict(scenario="Observed (50% free, 50% pay INR 25)", night_orders_8wk=round(cur.loc["TOTAL", "night_orders"]),
                        night_cm_8wk=round(cur.loc["TOTAL", "cm"]), cm_per_order=round(cur.loc["TOTAL", "cm_per_order"], 2)))
    df = pd.DataFrame(rows)
    ext = " Fees above INR 25 are an extrapolation beyond the tested range." if fee > 25 else ""
    text = (f"HYPOTHETICAL SIMULATION. If every night order paid INR {fee:g}, the 8-week night contribution margin would be "
            f"about {_fmt(df.night_cm_8wk[1])} (steady-state demand response) to {_fmt(df.night_cm_8wk[2])} (full-window response), "
            f"vs {_fmt(df.night_cm_8wk[0])} observed.")
    return Answer(question, "SIMULATION", sql=None, data=df, text=text,
                  caveats="Model assumes demand responds linearly to the fee between the two tested prices (INR 0 and 25), "
                          "AOV unchanged, stores and costs unchanged." + ext,
                  chart=dict(type="bar", x="scenario", y="night_cm_8wk"))


def _fmt(x):
    return f"INR {x:,.0f}"


def _offline(question: str) -> Answer:
    if offline.WHATIF_RE.search(question):
        return _simulate(question, offline.parse_fee(question))
    it = offline.match(question)
    if it is None:
        return Answer(question, "OFFLINE", error="This question is not in the offline query library. Try one of the "
                      "suggested questions, or enable LLM mode (set ANTHROPIC_API_KEY) for free-form questions.")
    sql = validate(it.sql)
    try:
        df = run_query(sql)
    except Exception as e:  # never fabricate
        return Answer(question, "OFFLINE", sql=sql, error=f"Query failed: {e}")
    return Answer(question, "OFFLINE", sql=sql, data=df, text=it.explain(df), chart=it.chart,
                  caveats="Answer from the vetted offline query library; numbers come straight from the result table.")


def ask(question: str) -> Answer:
    question = (question or "").strip()[:500]
    if not question:
        return Answer(question, "OFFLINE", error="Please type a question.")
    if not llm_available():
        return _offline(question)
    try:
        plan = _call_claude(SYSTEM, question, SQL_SCHEMA)
    except Exception as e:
        a = _offline(question)
        a.warnings.append(f"LLM unavailable ({type(e).__name__}); answered in OFFLINE mode.")
        return a
    if plan.get("is_fee_what_if"):
        return _simulate(question, plan.get("fee_inr"))
    if not plan.get("sql"):
        return Answer(question, "LLM", error="The assistant could not map this question to the available data: "
                      + plan.get("assumptions", ""))
    sql, df, err = plan["sql"], None, None
    for attempt in range(2):
        try:
            sql = validate(sql)
            df = run_query(sql)
            err = None
            break
        except (UnsafeSQL, Exception) as e:
            err = f"{type(e).__name__}: {e}"
            if attempt == 0 and not isinstance(e, UnsafeSQL):
                try:
                    plan = _call_claude(SYSTEM, f"{question}\n\nYour previous SQL failed:\n{sql}\nError: {err}\n"
                                                "Return a corrected query.", SQL_SCHEMA)
                    sql = plan.get("sql") or sql
                except Exception:
                    break
            else:
                break
    if df is None:
        return Answer(question, "LLM", sql=sql, error=f"The query could not be run safely ({err}). No answer is shown "
                      "rather than a guess.")
    table = df.head(50).to_csv(index=False)
    try:
        ex = _call_claude(
            "You explain query results to a non-technical CFO in 2-4 sentences. Use ONLY numbers that appear in "
            "the result table; do not estimate or add outside facts. Mention if the result is a correlation rather "
            "than a causal effect, and any limitation of the data.",
            f"Question: {question}\nSQL: {sql}\nAssumptions: {plan.get('assumptions', '')}\nResult table (CSV):\n{table}",
            EXPLAIN_SCHEMA)
        text, cav = ex["answer"], ex["caveats"]
    except Exception as e:
        text, cav = "Result table shown below (the explanation step failed).", str(e)
    a = Answer(question, "LLM", sql=sql, data=df, text=text, caveats=cav,
               chart=dict(type=plan.get("chart_type"), x=plan.get("x"), y=plan.get("y")))
    bad = grounding_check(text, df)
    if bad:
        a.warnings.append("Numbers not found in the result table (treat with caution): " + ", ".join(bad))
    return a
