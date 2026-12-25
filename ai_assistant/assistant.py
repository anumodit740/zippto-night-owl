"""Ask-the-Data / AI CFO Copilot orchestration.

Every question first passes the policy check (ai_assistant.policy), which refuses malicious and
unsupported questions and asks for clarification on vague ones. Then one of three modes runs:

LLM mode (ANTHROPIC_API_KEY or ANTHROPIC_AUTH_TOKEN set):
   question -> Claude writes ONE read-only SQL query against the semantic catalog (structured output)
            -> guard.validate -> sandboxed DuckDB -> (one repair attempt on error)
            -> Claude explains ONLY the returned table -> grounding check of every number.
OFFLINE mode (no credentials, SDK unavailable or API error): the vetted intent library.
SIMULATION: what-if questions about the delivery fee go to the deterministic simulator and are
labelled HYPOTHETICAL.

Every answer carries its SQL, sources, methodology, uncertainty, limitations and the interpretation
used. When a query fails the assistant says so and shows no numbers.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field

import pandas as pd

from ai_assistant import offline, policy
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
        "interpretation": {"type": "string", "description": "How the question was read (period, metric, scope)"},
        "assumptions": {"type": "string"},
        "is_fee_what_if": {"type": "boolean"},
        "fee_inr": {"type": "number"},
    },
    "required": ["sql", "chart_type", "x", "y", "interpretation", "assumptions", "is_fee_what_if", "fee_inr"],
    "additionalProperties": False,
}
EXPLAIN_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"}, "caveats": {"type": "string"}},
    "required": ["answer", "caveats"], "additionalProperties": False,
}

SYSTEM = ("You are the analytics assistant of Zippto, a 10-minute grocery app. You translate business questions "
          "into ONE read-only DuckDB SELECT query over the catalog below. Use only listed tables and columns. "
          "Never write DDL/DML, never read files, never return customer_id or order_id columns (aggregate instead), "
          "never use SELECT *. If the question cannot be answered from these tables, return an empty sql and say why "
          "in assumptions. If it is ambiguous, pick the most standard reading (since launch, night = 00-04 IST) and "
          "state it in interpretation. If the user asks what happens when the delivery fee changes, set "
          "is_fee_what_if=true and fee_inr to the fee they name (0 for free, -1 if no amount is given).\n" + SCHEMA +
          "\nEXAMPLES\n" + "\n".join(f"Q: {q}\nSQL: {s}" for q, s in EXAMPLES))


@dataclass
class Answer:
    question: str
    mode: str                      # "LLM", "OFFLINE", "SIMULATION", "POLICY"
    sql: str | None = None
    data: pd.DataFrame | None = None
    text: str = ""
    caveats: str = ""
    chart: dict | None = None
    warnings: list = field(default_factory=list)
    error: str | None = None
    status: str = "answered"       # "answered" | "refused" | "clarify" | "error"
    category: str = ""             # for refusals / clarifications: malicious | unsupported | ambiguous
    intent: str = ""
    sources: list = field(default_factory=list)
    methodology: str = ""
    uncertainty: str = ""
    limitations: str = ""
    interpretation: str = ""
    options: list = field(default_factory=list)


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
    client = anthropic.Anthropic(timeout=60.0, max_retries=1)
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
_NUM = re.compile(r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?")


def grounding_check(text: str, df: pd.DataFrame) -> list[str]:
    """Flag numbers in the explanation that do not appear (to rounding) in the result table.

    Every decimal and every integer above 31 must match a table value, its percentage form (x100), or
    its rounding. Small integers (week numbers, hours, '2 or more') are not checked."""
    vals = []
    for c in df.columns:
        if pd.api.types.is_numeric_dtype(df[c]):
            vals += [float(v) for v in df[c].dropna().tolist()]
        else:   # numbers quoted inside text cells (e.g. an action that says '76%')
            for cell in df[c].dropna().astype(str).head(200):
                vals += [float(t.replace(",", "")) for t in _NUM.findall(cell) if t.replace(",", "").lstrip("-").replace(".", "", 1).isdigit()]
    bad = []
    for tok in _NUM.findall(text):
        clean = tok.replace(",", "")
        try:
            x = float(clean)
        except ValueError:
            continue
        if "." not in clean and abs(x) <= 31:
            continue
        if not vals:
            bad.append(tok)
            continue
        ok = False
        for v in vals:
            for cand in (v, 100 * v, -v, -100 * v):
                tol = max(0.006 * abs(cand), 0.051 if "." in clean else 0.5)
                if abs(x - cand) <= tol or ("." not in clean and abs(x - round(cand)) <= 1):
                    ok = True
                    break
            if ok:
                break
        if not ok:
            bad.append(tok)
    return bad


def _tables_in(sql: str) -> list[str]:
    import sqlglot
    from sqlglot import exp
    try:
        tree = sqlglot.parse_one(sql, read="duckdb")
        ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
        return sorted({t.name.lower() for t in tree.find_all(exp.Table) if t.name.lower() not in ctes})
    except Exception:
        return []


FEE_GRID = [0.0, 15.0, 25.0, 35.0, 50.0]


def _simulate(question: str, fee: float | None) -> Answer:
    from ai_assistant.engine import DATA
    from src.bonus.whatif import Scenario, baseline_inputs, simulate
    econ = pd.read_parquet(DATA / "orders.parquet")
    users = pd.read_parquet(DATA / "experiment_users.parquet")[["customer_id", "experiment_group", "city"]]
    base = baseline_inputs(econ, users)
    cur = simulate(Scenario(), base).set_index("city")
    rows = [dict(scenario="Observed (50% free, 50% pay INR 25)", fee_inr=None, night_orders_8wk=round(cur.loc["TOTAL", "night_orders"]),
                 night_cm_8wk=round(cur.loc["TOTAL", "cm"]), cm_per_order=round(cur.loc["TOTAL", "cm_per_order"], 2))]
    fees = FEE_GRID if fee is None or fee < 0 else [float(fee)]
    for f in fees:
        for basis in (["steady", "full"] if len(fees) == 1 else ["steady"]):
            r = simulate(Scenario(fee=f, share_free=0.0 if f > 0 else 1.0, lift_basis=basis), base).set_index("city")
            rows.append(dict(scenario=f"All users pay INR {f:g} ({'steady-state' if basis == 'steady' else 'full-window'} demand response)",
                             fee_inr=f, night_orders_8wk=round(r.loc["TOTAL", "night_orders"]),
                             night_cm_8wk=round(r.loc["TOTAL", "cm"]), cm_per_order=round(r.loc["TOTAL", "cm_per_order"], 2)))
    df = pd.DataFrame(rows)
    obs = df.night_cm_8wk[0]
    if len(fees) == 1:
        f = fees[0]
        text = (f"HYPOTHETICAL SIMULATION. If every night order paid INR {f:g}, the 8-week night contribution margin would be "
                f"about {_fmt(df.night_cm_8wk[1])} (steady-state demand response) to {_fmt(df.night_cm_8wk[2])} (full-window "
                f"response), vs {_fmt(obs)} observed.")
    else:
        sim = df.iloc[1:].sort_values("fee_inr")
        tested = sim[sim.fee_inr <= 25]
        rising = bool(sim.night_cm_8wk.is_monotonic_increasing)
        text = ("HYPOTHETICAL SIMULATION. No fee was named, so a range of night fees is shown (everyone pays the same fee, "
                "steady-state demand response). " +
                "; ".join(f"INR {r.fee_inr:g}: {_fmt(r.night_cm_8wk)}" for r in sim.itertuples()) +
                f" over 8 weeks, vs {_fmt(obs)} observed. Within the tested range (INR 0 to 25) margin "
                f"{'rises' if tested.night_cm_8wk.is_monotonic_increasing else 'does not rise steadily'} with the fee. "
                "The rows above INR 25 are a straight-line extrapolation: the experiment only compared INR 0 and INR 25, "
                "so the real loss of demand at higher fees is unknown" +
                (" and the model's 'higher is always better' result should not be trusted. Test a higher fee in one "
                 "city before raising it." if rising else "."))
    ext = " Fees above INR 25 are an extrapolation beyond the tested range." if max(fees) > 25 else ""
    return Answer(question, "SIMULATION", sql=None, data=df, text=text,
                  caveats="HYPOTHETICAL: not an observed outcome.", chart=dict(type="bar", x="scenario", y="night_cm_8wk"),
                  intent="fee_what_if", sources=["src/bonus/whatif.py simulator", "orders", "experiment_users"],
                  methodology="Demand responds linearly to the fee between the two tested prices (INR 0 and INR 25): night "
                              "orders per user = control rate x (1 + L x (25 - fee) / 25), with L the experiment lift "
                              "(steady-state +3.7% from weeks 15-16, or full-window +14.9%). Margin per order and store costs "
                              "as observed.",
                  uncertainty="The two lift bases bracket the demand response; no confidence interval is computed for the P&L.",
                  limitations="AOV and costs assumed unchanged; no competitor reaction or long-run churn." + ext,
                  interpretation=("Fee change applied to all night orders, 8 weeks, current 16 night stores."))


def _fmt(x):
    return f"INR {x:,.0f}"


def _policy_answer(question: str, v: policy.Verdict) -> Answer:
    if v.action == "clarify":
        return Answer(question, "POLICY", status="clarify", category=v.category, text=v.reason,
                      options=list(policy.CLARIFY_OPTIONS))
    return Answer(question, "POLICY", status="refused", category=v.category, error=v.reason,
                  options=list(policy.CLARIFY_OPTIONS))


def _offline(question: str) -> Answer:
    if offline.WHATIF_RE.search(question):
        return _simulate(question, offline.parse_fee(question))
    it = offline.match(question)
    if it is None:
        return Answer(question, "OFFLINE", status="refused", category="unsupported",
                      error="This question is not in the offline query library, so no answer is given rather than a guess. "
                            "Try one of the suggested questions, or enable LLM mode (set ANTHROPIC_API_KEY) for free-form questions.",
                      options=list(policy.CLARIFY_OPTIONS))
    sql = validate(it.sql)
    try:
        df = run_query(sql)
        text = it.explain(df)
    except Exception as e:  # never fabricate
        return Answer(question, "OFFLINE", sql=sql, status="error", error=f"Query failed: {e}", intent=it.name)
    return Answer(question, "OFFLINE", sql=sql, data=df, text=text, chart=it.chart, intent=it.name,
                  caveats="Answer from the vetted offline query library; every number comes from the result table.",
                  sources=it.sources, methodology=it.methodology, uncertainty=it.uncertainty,
                  limitations=it.limitations, interpretation=it.interpretation)


def ask(question: str) -> Answer:
    question = (question or "").strip()[:500]
    if not question:
        return Answer(question, "POLICY", status="clarify", category="ambiguous", text="Please type a question.",
                      options=list(policy.CLARIFY_OPTIONS))
    v = policy.check(question)
    if v.action != "answer":
        return _policy_answer(question, v)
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
        return Answer(question, "LLM", status="refused", category="unsupported",
                      error="The assistant could not map this question to the available data: " + plan.get("assumptions", ""),
                      options=list(policy.CLARIFY_OPTIONS))
    sql, df, err = plan["sql"], None, None
    for attempt in range(2):
        try:
            sql = validate(sql)
            df = run_query(sql)
            err = None
            break
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
            if attempt == 0:
                try:
                    plan = _call_claude(SYSTEM, f"{question}\n\nYour previous SQL failed:\n{sql}\nError: {err}\n"
                                                "Return a corrected query.", SQL_SCHEMA)
                    sql = plan.get("sql") or sql
                except Exception:
                    break
            else:
                break
    if df is None:
        return Answer(question, "LLM", sql=sql, status="error",
                      error=f"The query could not be run safely ({err}). No answer is shown rather than a guess.")
    table = df.head(50).to_csv(index=False)
    try:
        ex = _call_claude(
            "You explain query results to a non-technical CFO in 2-4 sentences. Use ONLY numbers that appear in "
            "the result table; do not estimate or add outside facts. Say whether the result is descriptive, a "
            "correlation or a causal effect (only the randomised experiment supports causal claims), and mention any "
            "limitation of the data.",
            f"Question: {question}\nInterpretation: {plan.get('interpretation', '')}\nSQL: {sql}\n"
            f"Assumptions: {plan.get('assumptions', '')}\nResult table (CSV):\n{table}",
            EXPLAIN_SCHEMA)
        text, cav = ex["answer"], ex["caveats"]
    except Exception as e:
        text, cav = "Result table shown below (the explanation step failed).", str(e)
    a = Answer(question, "LLM", sql=sql, data=df, text=text, caveats=cav,
               chart=dict(type=plan.get("chart_type"), x=plan.get("x"), y=plan.get("y")),
               intent="llm_sql", sources=_tables_in(sql), methodology=plan.get("assumptions", ""),
               uncertainty="Descriptive query over the full cleaned data; no sampling error unless the question is about the experiment.",
               limitations=cav, interpretation=plan.get("interpretation", ""))
    bad = grounding_check(text, df)
    if bad:
        a.warnings.append("Numbers not found in the result table (treat with caution): " + ", ".join(bad))
    return a
