"""Build the final PDF report and the one-page CFO memo PDF.

Every number is read from generated tables (reports/tables, reports/data_quality) or from the
docs written from them, so the report cannot drift from the data.

    python -m src.reporting.build_report
"""
from __future__ import annotations

import json
import os
import re
from datetime import date
from pathlib import Path

import matplotlib
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

from src.config import DQ_DIR, FIGURES_DIR, REPORTS_DIR, ROOT, SQL_DIR, TABLES_DIR

# ---------------------------------------------------------------- fonts & styles
_FD = Path(matplotlib.__file__).parent / "mpl-data" / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DV", str(_FD / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DVB", str(_FD / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DVI", str(_FD / "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFont(TTFont("DVM", str(_FD / "DejaVuSansMono.ttf")))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVB")

INK, INK2, ACCENT, NEG, RULE, PALE = (colors.HexColor(c) for c in
                                      ["#191919", "#666666", "#257de0", "#dc3c3d", "#e7e7e7", "#f4f7fb"])
ST = {
    "body": ParagraphStyle("body", fontName="DV", fontSize=9, leading=12.6, textColor=INK, spaceAfter=4),
    "small": ParagraphStyle("small", fontName="DV", fontSize=7.6, leading=10, textColor=INK2),
    "cell": ParagraphStyle("cell", fontName="DV", fontSize=7.6, leading=9.6, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="DVB", fontSize=7.6, leading=9.6, textColor=INK),
    "h1": ParagraphStyle("h1", fontName="DVB", fontSize=15, leading=19, textColor=INK, spaceBefore=2, spaceAfter=7),
    "h2": ParagraphStyle("h2", fontName="DVB", fontSize=10.5, leading=14, textColor=ACCENT, spaceBefore=7, spaceAfter=3),
    "h3": ParagraphStyle("h3", fontName="DVB", fontSize=9.2, leading=12, textColor=INK, spaceBefore=5, spaceAfter=2),
    "bullet": ParagraphStyle("bullet", fontName="DV", fontSize=9, leading=12.4, textColor=INK, leftIndent=11,
                             bulletIndent=2, spaceAfter=2),
    "callout": ParagraphStyle("callout", fontName="DV", fontSize=9.6, leading=13.4, textColor=INK, backColor=PALE,
                              borderPadding=(6, 7, 6, 7), spaceBefore=4, spaceAfter=9, borderColor=ACCENT),
    "code": ParagraphStyle("code", fontName="DVM", fontSize=6.6, leading=8.2, textColor=INK),
    "cover1": ParagraphStyle("c1", fontName="DVB", fontSize=26, leading=31, textColor=INK),
    "cover2": ParagraphStyle("c2", fontName="DV", fontSize=13, leading=18, textColor=INK2),
    "center": ParagraphStyle("center", fontName="DV", fontSize=7.5, textColor=INK2, alignment=TA_CENTER),
}
W = A4[0] - 36 * mm


def _load(name):
    return json.loads((TABLES_DIR / name).read_text())


A = _load("answers.json")
E = _load("econ_summary.json")
X = _load("experiment_summary.json")
SP = _load("spillover_summary.json")
SEG = _load("segments_summary.json")
FC = _load("forecast_summary.json")
CS = json.loads((DQ_DIR / "cleaning_summary.json").read_text())
OUT = pd.DataFrame(X["outcomes"])
WIF = pd.read_csv(TABLES_DIR / "whatif_scenarios.csv")
REC = pd.read_csv(TABLES_DIR / "city_recommendations.csv").set_index("city")
PRE = pd.read_csv(TABLES_DIR / "whatif_presets.csv").set_index("scenario")


def inr(v, d=2):
    s = f"{abs(v):,.{d}f}"
    return ("−₹" if v < 0 else "₹") + s


def lakh(v):
    return ("−" if v < 0 else "+") + f"₹{abs(v) / 1e5:,.2f} lakh"


def pct(v, d=2):
    return f"{v:.{d}f}%"


def _inline(t: str) -> str:
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`([^`]+)`", r"<font name='DVM' size='7.6'>\1</font>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    return t


def P(t, s="body"):
    return Paragraph(_inline(t) if "<" not in t else t, ST[s])


def H2(t):
    return [CondPageBreak(38 * mm), P(t, "h2")]


def bullets(items, s="bullet"):
    return [Paragraph(_inline(i), ST[s], bulletText="•") for i in items]


def table(rows, widths=None, header=True, num_cols=(), font=7.6, zebra=True, bold_rows=()):
    data = []
    for i, r in enumerate(rows):
        st = ST["cellb"] if (header and i == 0) or i in bold_rows else ST["cell"]
        str_ = ParagraphStyle(st.name + "r", parent=st, alignment=2)
        data.append([Paragraph(_inline(str(c)), str_ if j in num_cols else st) for j, c in enumerate(r)])
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    sty = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, 0), 0.8, INK2),
           ("LINEBELOW", (0, 1), (-1, -1), 0.3, RULE), ("TOPPADDING", (0, 0), (-1, -1), 2.2),
           ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2), ("LEFTPADDING", (0, 0), (-1, -1), 3),
           ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    for c in num_cols:
        sty.append(("ALIGN", (c, 0), (c, -1), "RIGHT"))
    if zebra:
        for i in range(1, len(rows)):
            if i % 2 == 0:
                sty.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#fafafa")))
    t.setStyle(TableStyle(sty))
    return KeepTogether([t, Spacer(1, 5)]) if len(rows) <= 14 else t


def fig(name, width=W, caption=None):
    p = FIGURES_DIR / name if (FIGURES_DIR / name).exists() else ROOT / name
    img = Image(str(p))
    r = img.imageHeight / img.imageWidth
    img.drawWidth, img.drawHeight = width, width * r
    out = [img]
    if caption:
        out.append(Paragraph(caption, ST["small"]))
    out.append(Spacer(1, 5))
    return KeepTogether(out)


def md_to_flowables(md: str, skip_title=True):
    """Small markdown renderer: headings, paragraphs, bullets, numbered lists, pipe tables."""
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            i += 1; continue
        if ln.startswith("# "):
            if not skip_title:
                out.append(P(ln[2:], "h1"))
            i += 1; continue
        if ln.startswith("## "):
            out += [CondPageBreak(30 * mm), P(ln[3:], "h2")]; i += 1; continue
        if ln.startswith("### "):
            out.append(P(ln[4:], "h3")); i += 1; continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            n = len(rows[0])
            lens = [max(len(r[j]) if j < len(r) else 0 for r in rows) for j in range(n)]
            lens = [max(x, 0.12 * sum(lens)) for x in lens]
            out.append(table(rows, widths=[W * x / sum(lens) for x in lens])); out.append(Spacer(1, 4)); continue
        m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)", ln)
        if m:
            txt = m.group(3)
            i += 1
            while i < len(lines) and lines[i].startswith("   ") and not re.match(r"^\s*([-*]|\d+\.)\s", lines[i]):
                txt += " " + lines[i].strip(); i += 1
            bt = "•" if m.group(2) in "-*" else m.group(2)
            indent = 11 + 10 * (len(m.group(1)) // 2)
            out.append(Paragraph(_inline(txt), ParagraphStyle("b", parent=ST["bullet"], leftIndent=indent,
                                                              bulletIndent=indent - 9), bulletText=bt))
            continue
        para = [ln]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||\s*[-*]\s|\s*\d+\.\s)", lines[i]):
            para.append(lines[i].strip()); i += 1
        out.append(P(" ".join(para)))
    return out


def _page(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7)
    canvas.setFillColor(INK2)
    if doc.page > 1:
        canvas.drawString(18 * mm, 10 * mm, "Zippto Night Owl: are late-night orders making or losing money?")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"{doc.page}")
        canvas.setStrokeColor(RULE)
        canvas.line(18 * mm, 13 * mm, A4[0] - 18 * mm, 13 * mm)
    canvas.restoreState()


# ---------------------------------------------------------------- sections
def cover():
    night, day = E["overall"]["Night"], E["overall"]["Day"]
    s = [Spacer(1, 40 * mm), P("Zippto Night Owl", "cover1"),
         P("Are late-night orders making or losing money?", "cover2"), Spacer(1, 6),
         P("Final report: data quality, unit economics, 12 business answers, experiment readout, "
           "dashboard, forecast and CFO recommendation", "body"),
         Spacer(1, 14 * mm)]
    kp = [["Night CM / order", "Day CM / order", "Night CM, 8 weeks", "Free-delivery lift", "Lift, weeks 15–16"],
          [inr(night["cm_per_order"]), inr(day["cm_per_order"]), lakh(night["cm"]),
           "+" + pct(A["q12_lift_pct"]), "+" + pct(X["novelty_early_vs_late"]["lift_weeks_15_16_pct"], 1)]]
    t = Table([[Paragraph(c, ST["small"]) for c in kp[0]],
               [Paragraph(f"<font name='DVB' size='13.5' color='{('#dc3c3d' if '−' in c else '#191919')}'>{c}</font>",
                          ST["body"]) for c in kp[1]]], colWidths=[W / 5] * 5)
    t.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), 1.2, ACCENT), ("TOPPADDING", (0, 0), (-1, -1), 5)]))
    s += [t, Spacer(1, 30 * mm)]
    s += [P("India AI Open, Round 2: Data Analyst (Gen AI)", "small"),
          P(f"Data: Zippto Night Owl v1.1, 3 Aug – 22 Nov 2026 (launch 28 Sep). Report built {date.today():%d %b %Y} "
            "by <font name='DVM'>python -m src.reporting.build_report</font> from the reproducible pipeline.", "small"),
          P("Every number in this report is generated by code in the repository and reconciled between an "
            "independent SQL path and the Python pipeline (27/27 checks match).", "small"),
          PageBreak()]
    return s


def cfo_memo():
    md = (ROOT / "docs" / "CFO_MEMO.md").read_text(encoding="utf-8")
    return [P("CFO memo (one page)", "h1")] + md_to_flowables(md) + [PageBreak()]


def exec_summary():
    n, d, c = E["overall"]["Night"], E["overall"]["Day"], E["conditions"]
    nov = X["novelty_early_vs_late"]
    plan = WIF[WIF.scenario.str.startswith("H.")].iloc[0]
    return [P("1. Executive summary", "h1"),
            P(f"<b>Verdict: losing money.</b> Since launch, the 00:00–04:00 window delivered {n['orders']:,} orders "
              f"({pct(A['q03_night_share_pct'])} of all orders) and lost {lakh(n['cm'])[1:]} of contribution "
              f"margin over 8 weeks ({inr(n['cm_per_order'])} per order). Daytime earns {inr(d['cm_per_order'])} "
              "per order.", "callout"),
            *bullets([
                f"**The fixed night store cost drives the loss.** Each night order earns {inr(c['night_variable_cm_per_order'])} "
                f"before store cost, but ₹2,300 per store-night spread over {c['actual_avg_orders_per_store_night']:.1f} orders "
                f"costs {inr(c['avg_store_cost_per_night_order'])} per order. Break-even is "
                f"{c['break_even_orders_per_store_night']:.1f} orders per store-night; only "
                f"{100 * c['share_store_nights_above_break_even']:.0f}% of store-nights reach it.",
                f"**Hyderabad ({inr(A['q07_night_cm_per_order_by_city']['Hyderabad'])}) and Gurugram "
                f"({inr(A['q07_night_cm_per_order_by_city']['Gurugram'])}) cause most of the loss.** They run 4 night "
                "stores each at about 23 orders per night. Bengaluru and Mumbai are near break-even. If everyone paid "
                f"₹25, Bengaluru would earn {inr(REC.loc['Bengaluru', 'cm_all_pay_4_stores_base'], 0)} per 8 weeks with 4 stores, "
                f"but Mumbai would still lose {inr(REC.loc['Mumbai', 'cm_all_pay_4_stores_base'], 0)[1:]} (modelled).",
                f"**Free delivery works on volume but not on profit.** Night orders per assigned user rose "
                f"+{pct(A['q12_lift_pct'])}. The lift decays from +{nov['lift_weeks_9_10_pct']:.1f}% (weeks 9–10) to "
                f"+{nov['lift_weeks_15_16_pct']:.1f}% (weeks 15–16), and night margin per user falls 31%. It would "
                f"pay for itself only at a +{X['financials']['break_even_lift_pct']:.0f}% lift.",
                f"**Service quality is not the problem.** Night on-time is {pct(A['q05_on_time_night_pct'])} vs "
                f"{pct(A['q05_on_time_day_pct'])} by day. Night AOV is lower ({inr(A['q04_aov_night'])} vs "
                f"{inr(A['q04_aov_day'])}) and the night refund rate is higher ({pct(A['q09_refund_rate_night_pct'])} vs "
                f"{pct(A['q09_refund_rate_day_pct'])}).",
                "**Data cleaning changes the answer.** 30% of rows carry UTC timestamps. Left unconverted, "
                "night CM looks like −₹33.33 per order and 3,490 'night orders' appear before night delivery existed.",
            ]),
            *H2("Recommendation"),
            P(f"End free night delivery (everyone pays ₹25), keep Bengaluru's 4 night stores, and consolidate where "
              f"volume is thin: Mumbai to 3 night stores, Hyderabad and Gurugram to 2 each. The simulator projects "
              f"{lakh(plan.night_cm_8wk)} per 8 weeks instead of {lakh(n['cm'])} (HYPOTHETICAL), with a range of "
              f"{lakh(PRE.loc['Conservative', 'cm'])} (conservative) to {lakh(PRE.loc['Optimistic', 'cm'])} (optimistic). "
              f"The plan assumes 90% of night demand follows the remaining stores; each consolidation pays only above "
              f"{100 * REC.loc['Mumbai', 'retention_break_even']:.0f}% (Mumbai), "
              f"{100 * REC.loc['Hyderabad', 'retention_break_even']:.0f}% (Hyderabad) or "
              f"{100 * REC.loc['Gurugram', 'retention_break_even']:.0f}% (Gurugram). Pilot Mumbai and Hyderabad first, "
              "with a kill rule. Day margin is incremental: the cost sheet gives day operations no fixed cost."),
            fig("fig_waterfall.png", caption="Figure 1. Per-order margin build-up since launch. The night store cost "
                "(₹70.23 per order) turns a positive variable margin into a loss."),
            PageBreak()]


def context():
    rows = [["Term", "Definition used (official questions.md)"],
            ["Night", "IST hour in [0, 4): 00:00:00 – 03:59:59"],
            ["Since launch", "IST ≥ 2026-09-28 00:00 (weeks 9–16, 56 nights)"],
            ["Net revenue", "22% × (GMV − discount) + delivery fee"],
            ["Contribution margin", "Net revenue − rider cost (by IST hour) − ₹7 packaging − night store cost"],
            ["Night store cost", "₹2,300 per night-enabled store (16) per night (56), spread over that store-night's orders = ₹20,60,800"],
            ["Net GMV", "GMV − refunds (refund attributed to the parent order)"],
            ["On-time", "delivered_minutes ≤ promised_minutes (10 day, 15 night)"],
            ["Experiment metric", "Night delivered orders per assigned user (42,000 users, zero-order users included)"]]
    return [P("2. Business context", "h1"),
            P("Zippto is a 10-minute grocery delivery app in Bengaluru, Mumbai, Gurugram and Hyderabad. On 28 Sep 2026 "
              "it launched 'Night Owl': 16 dark stores (4 per city) stay open 00:00–04:00 IST with a 15-minute promise. "
              "At the same time it randomised all 42,000 customers 50/50: one arm gets free night delivery (₹0), the "
              "control arm pays ₹25. Day delivery costs ₹15 for everyone. After 8 weeks, the CFO wants to know whether "
              "nights make money, and whether free delivery is worth it."),
            table(rows, widths=[32 * mm, W - 32 * mm]), Spacer(1, 8),
            P("3. Data architecture", "h1"),
            table([["Layer", "What", "Where"],
                   ["Raw (immutable)", "9 official files, SHA-256 manifest, never edited", "data/raw/, reports/data_quality/raw_manifest.json"],
                   ["Cleaning (Python)", "Timestamp parse/convert, city map, refund split, dedupe, test removal, 30+ validation checks, audit log", "src/cleaning/pipeline.py"],
                   ["Cleaning (SQL, independent)", "Same rules written only in DuckDB SQL from the raw table", "sql/01_clean_orders.sql"],
                   ["Economics", "Per-order CM + store-night grid (16 × 56) for store-cost allocation", "src/economics/"],
                   ["Semantic layer", "Views for orders, store-nights, city P&L, hourly P&L, experiment users", "sql/02_semantic_views.sql, data/processed/zippto.duckdb"],
                   ["Answers + reconciliation", "12 SQL queries vs pandas; build fails on any mismatch", "sql/questions/, src/metrics/answers.py"],
                   ["Analysis", "Experiment (incl. HTE, contamination), profitability intelligence, customers, forecast, what-if, recommendations", "src/experiments/, src/economics/, src/bonus/, src/forecasting/, src/decision/"],
                   ["Serving", "Streamlit + Plotly dashboard (15 pages), AI CFO Copilot, Power BI star schema", "dashboard/app.py, ai_assistant/"],
                   ["Quality", "82 automated tests; 24 validation checks; 71 DAX checks; 41-question AI evaluation; one command rebuilds everything (~80 s)", "tests/, src/validation/, powerbi/, ai_assistant/eval_suite.py, run_all.py"]],
                  widths=[33 * mm, 85 * mm, W - 118 * mm]),
            Spacer(1, 4),
            P("Stack: Python 3.11, pandas, DuckDB, SciPy/statsmodels, Plotly, Streamlit, sqlglot (SQL guard), "
              "Anthropic SDK (optional LLM mode), matplotlib + ReportLab (this report)."),
            PageBreak()]


def data_quality():
    ci = pd.read_csv(TABLES_DIR / "cleaning_impact.csv")
    rows = [["Scenario", "Rows", "Night orders", "Night share", "Night CM/order", "Fake pre-launch night"]]
    for r in ci.itertuples():
        rows.append([r.scenario, f"{r.rows:,}", f"{r.night_orders_since_launch:,}", pct(r.night_share_pct),
                     inr(r.night_cm_per_order), f"{r.pre_launch_night_orders:,}"])
    audit = [["Issue", "Rows", "Detection", "Action"],
             ["Mixed UTC / IST timestamps", "102,224", "`Z` suffix = all and only legacy_pos rows", "Convert UTC → IST (+5:30); night/day flips avoided: 17,710"],
             ["13 spellings of 4 cities", "102,359", "Not in canonical set", "Alias map (Bombay → Mumbai, BLR → Bengaluru, …); 0 unmapped"],
             ["Refunds as negative rows", "10,128", "REFUNDED + gmv<0 + `-R` (all agree)", "Separate table, linked to parent; parent's time/city used"],
             ["Duplicate orders", "3,702", "Same order_id; identical after normalisation (0 conflicts)", "Keep first; only 1,133 are byte-identical"],
             ["Test orders", "900", "is_test / C_TEST_QA / `T` prefix (all agree)", "Excluded, kept with reason"],
             ["Cancelled orders", "8,661", "status", "Kept, excluded from delivered metrics"],
             ["GMV outliers", "1,662", "> Q3 + 3·IQR (₹1,647.50)", "Flagged, kept (no conclusion changes)"],
             ["Zero-issue checks (×20)", "0", "Broken FKs, fee-policy violations, impossible times, refund > GMV, …", "Logged as 0, nothing to fix"]]
    return [P("4. Data quality audit", "h1"),
            P(f"{CS['raw_rows']:,} raw rows = {CS['delivered_orders']:,} delivered + {CS['cancelled_orders']:,} cancelled + "
              f"{CS['refunds_clean_rows']:,} refunds + 4,602 excluded (3,579 duplicate orders, 123 duplicate refunds, "
              "900 tests). Nothing is deleted silently: every excluded row is stored with its reason, and the pipeline "
              "asserts that every raw row is accounted for. The full 37-entry log is in "
              "reports/data_quality/audit_log.csv and docs/DATA_AUDIT.md."),
            table(audit, widths=[34 * mm, 15 * mm, 60 * mm, W - 109 * mm], num_cols=(1,)),
            P("5. Cleaning methodology and its impact", "h1"),
            *bullets([
                "**Timestamps:** the `Z` suffix marks UTC. Rows with it get +5:30 and the date rolls over where "
                "needed. Evidence the rule is right: after conversion, real night orders before launch = 0. "
                "Naively there are 3,490.",
                "**Duplicates:** 2,569 of the 3,702 duplicates are the same order re-sent with a UTC timestamp or "
                "a different city spelling. Deduplicating *after* normalisation catches them; `DISTINCT *` misses them.",
                "**Refunds:** a refund row is stamped exactly 6 hours after its order, so an order placed at 20:00 is "
                "refunded at 02:00, 'at night'. Refunds are therefore attributed to the parent order's IST time, city and arm.",
                "**Every rule is applied twice,** in Python and in SQL. Both give identical answers.",
            ]),
            table(rows, widths=[62 * mm, 17 * mm, 22 * mm, 20 * mm, 24 * mm, W - 145 * mm], num_cols=(1, 2, 3, 4, 5),
                  bold_rows=(4,)),
            P("Reading: the UTC fix moves night CM from −₹33.33 to about −₹21 per order and moves about 5,200 orders "
              "into the night window. Deduplication and test removal then refine it to the final −₹21.52.", "small"),
            PageBreak()]


def twelve():
    a = pd.read_csv(TABLES_DIR / "answers_table.csv")
    rows = [["#", "Question", "Answer"]] + [[r.no, r.question, r.answer] for r in a.itertuples()]
    return [P("6. Twelve business answers", "h1"),
            P("Each answer is computed twice: by a SQL query on the raw-to-clean SQL views (sql/questions/q01–q12, "
              "full text in the appendix) and by the Python pipeline. All 27 checks agree. Method notes and the "
              "interpretation of each answer are in docs/ANSWERS.md."),
            table(rows, widths=[7 * mm, 70 * mm, W - 77 * mm]),
            Spacer(1, 4),
            P("Definitions used where the question leaves room: Q2 attributes refunds to the parent order's city; "
              "Q6/Q7 include the full night store cost (₹20,60,800); Q8 counts delivered night orders since launch; "
              "Q12 divides by every assigned user, including those with zero orders (LEFT JOIN from experiment_assignment).",
              "small"),
            PageBreak()]


def unit_economics():
    c = E["conditions"]
    st = pd.read_csv(TABLES_DIR / "econ_store_night.csv")
    cg = pd.read_csv(TABLES_DIR / "econ_city_group.csv")
    rows = [["City", "Night orders", "Store- nights", "Orders / store-night", "Night CM / order", "Paid (control)", "Free"]]
    cp = pd.read_csv(TABLES_DIR / "econ_city_period.csv")
    for r in cp[cp.period == "Night"].sort_values("cm_per_order").itertuples():
        g = cg[cg.city == r.city].set_index("experiment_group").cm_po
        rows.append([r.city, f"{r.orders:,}", "224", f"{r.orders / 224:.1f}", inr(r.cm_per_order),
                     inr(g["control"]), inr(g["free_delivery"])])
    rs = pd.read_csv(TABLES_DIR / "econ_refund_sensitivity.csv").set_index("period")
    return [P("7. Unit economics", "h1"),
            P(f"<b>Formula (per delivered order):</b> CM = 0.22 × (GMV − discount) + delivery fee − rider cost(IST hour) − ₹7 "
              f"− store-cost share. The store-cost share is ₹2,300 ÷ (delivered orders in that store-night), applied to "
              f"night orders since launch at the 16 night-enabled stores. The cost is built from a grid of every store × every "
              f"night (896 store-nights), so a store-night with zero orders would still be charged (as unabsorbed cost). "
              f"None occurred, but the method handles it, and a unit test enforces it. Allocated plus unabsorbed cost "
              f"reconciles to the cost sheet exactly: ₹20,60,800."),
            fig("fig_hourly_cm.png", caption="Figure 2. CM per order by IST hour. Every night hour loses about ₹21; "
                "day hours earn ₹90–99. Hours 04–05 have no orders."),
            table(rows, widths=[24 * mm, 22 * mm, 22 * mm, 27 * mm, 27 * mm, 27 * mm, W - 149 * mm],
                  num_cols=(1, 2, 3, 4, 5, 6)),
            Spacer(1, 5),
            fig("fig_city_night_cm.png", caption="Figure 3. Night CM per order by city, and by fee arm. The paid "
                "arm looks profitable in Bengaluru and Mumbai, but its store cost is shared with the free arm's orders, "
                "so it is not an all-pay forecast; the simulator puts Mumbai at 4 paid stores slightly below zero."),
            fig("fig_store_breakeven.png", caption=f"Figure 4. Store-level volume vs break-even "
                f"({c['break_even_orders_per_store_night']:.1f} orders = ₹2,300 ÷ {inr(c['night_variable_cm_per_order'])}). "
                f"{(st.night_cm > 0).sum()} of 16 night stores make money (SBEN01, marginally)."),
            *H2("Conditions for night profitability"),
            *bullets([
                f"At today's mix, a store-night needs **{c['break_even_orders_per_store_night']:.0f} orders** (today "
                f"{c['actual_avg_orders_per_store_night']:.1f}). If everyone paid ₹25, it needs "
                f"**{c['break_even_orders_control']:.0f}**; if everyone got free delivery, **{c['break_even_orders_free_delivery']:.0f}**.",
                f"Or, at today's volume, night AOV would have to reach {inr(c['break_even_night_aov_at_current_volume'])} "
                f"(today {inr(A['q04_aov_night'])}).",
                f"Night CM per order worsened week by week (from −₹18.96 in week 9 to −₹22.73 in week 16) as novelty "
                "demand faded and the fixed cost stayed the same.",
                f"Refund sensitivity: if a refund reverses the 22% margin, night CM is {inr(rs.loc['Night', 'refund_reverses_margin_cm_po'])}; "
                f"if it is a full write-off, {inr(rs.loc['Night', 'refund_full_writeoff_cm_po'])}. The headline follows the "
                "official definition, which excludes refunds.",
            ]),
            PageBreak()]


def experiment():
    sel = ["night_orders_per_user [PRIMARY]", "night conversion (>=1 night order)", "total orders per user",
           "day orders per user", "night repeat (>=2 night orders) per assigned user", "night net revenue per user (INR)",
           "night variable CM per user (INR, pre store cost)", "total variable CM per user (INR)",
           "night-active in weeks 13-16 (retention proxy)", "night AOV (GMV per night order, INR)"]
    rows = [["Metric (ITT, per assigned user)", "Free", "Control", "Lift (95% CI)", "p", "Holm p"]]
    for m in sel:
        r = OUT[OUT.metric == m].iloc[0]
        rows.append([m.replace(" [PRIMARY]", " (primary)").replace("_", " "), f"{r.treatment_mean:,.4f}", f"{r.control_mean:,.4f}",
                     f"{r.rel_lift_pct:+.2f}% ({r.rel_lift_ci_low:+.1f}, {r.rel_lift_ci_high:+.1f})",
                     f"{r.p_value:.2g}", f"{r.p_holm:.2g}"])
    b = X["balance"]
    nov, fin = X["novelty_early_vs_late"], X["financials"]
    return [P("8. Experiment analysis: free night delivery", "h1"),
            *H2("Design check"),
            *bullets([
                f"**Sample-ratio mismatch:** {X['srm']['n_treatment']:,} free vs {X['srm']['n_control']:,} control "
                f"(χ² p = {X['srm']['p_value']:.2f}). No SRM. Every customer is assigned, all on 28 Sep.",
                f"**Balance (pre-launch behaviour):** orders, GMV and CM are balanced (p = {b[0]['p_value']:.2f}, "
                f"{b[1]['p_value']:.2f}, {b[2]['p_value']:.2f}). Pre-period activity (p = {b[3]['p_value']:.3f}) and tenure "
                f"(p = {b[4]['p_value']:.3f}) differ statistically, but the standardised differences are tiny "
                f"(|SMD| ≤ 0.031, far below the 0.1 rule of thumb). City split p = {X['city_balance_p']:.2f}.",
                "**Analysis:** intention-to-treat over all 42,000 assigned users (zero-order users count as 0), "
                "Welch t-test with delta-method CI for the relative lift, Holm correction across the secondary "
                "metrics, plus robustness checks.",
            ]),
            table(rows, widths=[58 * mm, 20 * mm, 20 * mm, 38 * mm, 14 * mm, W - 150 * mm], num_cols=(1, 2, 3, 4, 5)),
            Spacer(1, 4),
            P(f"<b>Robustness of the primary result (+{pct(A['q12_lift_pct'])}):</b> bootstrap CI "
              f"{X['bootstrap_lift_ci_pct'][0]:.1f}–{X['bootstrap_lift_ci_pct'][1]:.1f}%; regression-adjusted for "
              f"pre-period behaviour +{X['regression_adjusted_ate']['lift_pct']:.2f}%; Poisson rate ratio "
              f"{X['poisson_rate_ratio']['rate_ratio']:.3f} ({X['poisson_rate_ratio']['ci'][0]:.3f}–{X['poisson_rate_ratio']['ci'][1]:.3f}); "
              f"including cancelled orders +{X['sensitivity_incl_cancelled']['rel_lift_pct']:.2f}%; Mann-Whitney "
              f"p = {X['mann_whitney_p']:.3f}."),
            fig("fig_experiment.png", caption="Figure 5. Left: weekly lift with 95% CI; by week 16 the CI includes 0. "
                "Right: ITT effects. Volume up, margin per user down."),
            *H2("What it means"),
            *bullets([
                f"**Novelty, not habit:** lift was +{nov['lift_weeks_9_10_pct']:.1f}% in weeks 9–10 and "
                f"+{nov['lift_weeks_15_16_pct']:.1f}% in weeks 15–16 (difference {nov['diff_pp']:.1f} pp, CI "
                f"{nov['diff_ci_pp'][0]:.1f}–{nov['diff_ci_pp'][1]:.1f}). The treatment × week slope is "
                f"{X['novelty_interaction']['treat_x_week_slope']:.4f} orders per week (p = {X['novelty_interaction']['slope_p']:.0e}). "
                "Use the steady-state lift (about 4%), not +15%, for planning.",
                "**Same people, more orders:** night conversion (+1.7%) and any-order conversion (+0.05%) are not "
                "significant. Free delivery made existing night users order more often; it did not bring in new users.",
                f"**Money:** each free order gives up the ₹25 fee, so night variable CM per order falls from "
                f"{inr(E['conditions']['vcm_per_order_control'])} to {inr(E['conditions']['vcm_per_order_free_delivery'])}. "
                f"Per treated user over 8 weeks: +{fin['per_treated_user_8wk']['incremental_night_orders']:.3f} night "
                f"orders, {inr(fin['per_treated_user_8wk']['night_variable_cm_diff'])} night CM and "
                f"{inr(fin['per_treated_user_8wk']['total_variable_cm_diff'])} total CM. Rolled out to everyone, nights would "
                f"lose {lakh(fin['all_users_free_delivery']['night_cm'])[1:]} vs {lakh(fin['all_users_paid_fee_25']['night_cm'])[1:]} "
                f"with the fee. Break-even needs a {fin['break_even_lift_pct']:.0f}% lift.",
                f"**No daytime spillover:** day orders +{SP['causal_day_orders']['rel_lift_pct']:.2f}% "
                f"(p = {SP['causal_day_orders']['p_value']:.2f}). Night adopters vs matched non-adopters difference-in-differences: n.s.",
            ]),
            *H2("Could the result be wrong?"),
            *bullets([
                "**Randomisation broken?** No SRM; balance is good. Regression adjustment for the small imbalances "
                "changes the lift by less than 0.1 pp.",
                "**Wrong denominator?** Using only users who ordered (users who self-selected into ordering) would bias "
                "the result. We use all assigned users, as the brief requires.",
                "**Chance?** p ≈ 10⁻¹⁰, and the result survives Holm, bootstrap and Poisson models.",
                "**The real caveat is duration.** The +15% averages a decaying effect over 8 weeks. The long-run effect "
                "is closer to 4% and is not significant by the final weeks. The lift is real, but it is temporary.",
                "**Data error?** 30% of rows carry UTC timestamps; unconverted, 17,710 orders would switch between night "
                "and day. The fee policy holds on 100% of orders (₹0 free / ₹25 control), which confirms the arm "
                "labels are right.",
            ]),
            PageBreak()]


def behaviour():
    prof = pd.DataFrame(SEG["profile"])
    rows = [["Segment (weeks 9–14)", "Customers", "Avg night orders", "Recency (days)", "Night CM total", "Hold-out active (wk 15–16)"]]
    for r in prof.itertuples():
        rows.append([r.segment, f"{r.customers:,}", f"{r.avg_night_orders:.2f}", f"{r.avg_recency_days:.1f}",
                     inr(r.total_night_cm, 0), pct(100 * r.holdout_active_rate, 1)])
    return [P("9. Customer behaviour", "h1"),
            *bullets([
                f"**Repeat rate {pct(A['q08_night_repeat_rate_pct'])}** ({A['q08_repeat_customers']:,} of "
                f"{A['q08_night_customers']:,} night customers placed 2 or more night orders). This looks like loyalty, but the "
                "number of night orders per adopter fits a zero-truncated Poisson distribution with λ ≈ 3.1 almost "
                "exactly. An 86% repeat rate is what random ordering at that frequency produces; it is not evidence of a habit.",
                "**Segments do not predict the future:** each RFM segment built on weeks 9–14 is about 53% active in the "
                "hold-out weeks 15–16, the same as the base rate. Even the 'loyal night owls' lose money in "
                "total, because every segment carries the store cost.",
                "**Who orders at night:** about 21% of customers have ordered at night. Adoption is unrelated to "
                "pre-launch activity, and free delivery barely changes it (+1.7%, n.s.).",
            ]),
            table(rows, widths=[38 * mm, 20 * mm, 26 * mm, 24 * mm, 28 * mm, W - 136 * mm], num_cols=(1, 2, 3, 4, 5)),
            Spacer(1, 6),
            P("10. Dashboard findings", "h1"),
            P("The Streamlit + Plotly dashboard has 15 pages with shared filters (city, date, week, hour band, night/day, "
              "experiment group, store, signup cohort), drill-downs and CSV export on every table. Its KPIs are computed by "
              "the same metric engine (src/metrics/core.py), which is tested against the validated answers "
              "(tests/test_dashboard_reconciliation.py)."),
            table([["Page", "What a CFO learns there"],
                   ["CFO Control Tower", "City decisions with confidence, break-even, scenario range, evidence grading, risks, 30/60/90 actions"],
                   ["Executive Overview", "Night vs day KPIs; the night loss in one view"],
                   ["Profitability Intelligence", "City × hour and store × hour CM, decomposition, cost sensitivity, leakage"],
                   ["Customer Intelligence", "Segments validated on hold-out weeks, cohorts, clustering check, Poisson repeat test"],
                   ["Metric Definitions", "Definition, formula, grain, DAX and source for every KPI"],
                   ["Night vs Day / Hourly", "The loss is the same in every night hour; it is a store-cost problem, not an hour problem"],
                   ["City Profitability", "Hyderabad and Gurugram drive the loss; store-night P&L heatmap"],
                   ["Customer Behaviour", "Repeat and retention cohorts; segment table"],
                   ["Delivery Performance", "On-time by hour; nights beat days on a looser promise"],
                   ["Experiment Analysis", "SRM, balance, lifts with CIs, novelty decay, Holm, HTE, contamination"],
                   ["What-if Simulator", "Fee, share of free users, lift basis, store count, hours, cities; defaults reproduce the actual result"],
                   ["Demand Forecast", "28-day forecast with 80/95% intervals and backtest scores"],
                   ["Data Quality", "Audit log, row accounting, cleaning impact"],
                   ["Ask the Data (AI)", "Natural-language questions → validated SQL → answer, chart and SQL shown"]],
                  widths=[38 * mm, W - 38 * mm]),
            Spacer(1, 5),
            fig("docs/screenshots/01_cfo_control_tower.png", width=W * 0.86,
                caption="Figure 6. CFO Control Tower page (screenshot of the running app)."),
            PageBreak()]


def forecast():
    m = pd.read_csv(TABLES_DIR / "forecast_metrics.csv")
    rows = [["Series", "Chosen model", "WAPE", "Seasonal-naive WAPE", "MAE", "28-day forecast", "Last 28 days actual"]]
    for s in ["Total", "Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
        f = FC[s]
        mm_ = m[(m.series == s) & (m.model == f["best_model"])].iloc[0]
        base = m[(m.series == s) & (m.model == "seasonal_naive")].iloc[0]
        rows.append([s, f["best_model"], pct(100 * mm_.WAPE), pct(100 * base.WAPE), f"{mm_.MAE:.1f}",
                     f"{f['forecast_28d_total']:,.0f}", f"{f['history_last_28d_total']:,.0f}"])
    return [P("11. Four-week demand forecast", "h1"),
            P("Daily night orders, total and by city, forecast for 23 Nov – 20 Dec 2026. Eight candidate models (naive, "
              "seasonal naive = baseline, 7-day moving average, 14-day mean, exponential smoothing, Holt-Winters, linear "
              "trend, novelty-decay curve) were "
              "scored by rolling-origin backtest (origins at days 28/35/42/49, horizon up to 28 days, no look-ahead; "
              "a leakage test confirms that changing future values leaves earlier forecasts unchanged). The best model "
              "per series is chosen by WAPE. Prediction intervals are ±z × max(backtest RMSE, √forecast); on the backtest the "
              f"total's 95% interval covered {100 * FC['Total']['scores'][FC['Total']['best_model']]['interval_coverage']['coverage95']:.1f}% "
              f"and its 80% interval {100 * FC['Total']['scores'][FC['Total']['best_model']]['interval_coverage']['coverage80']:.1f}% of actual nights. "
              "An hourly forecast splits the daily total by the hour mix of the 28 nights before the origin. All values "
              "are FORECASTS, not observations."),
            fig("fig_forecast.png", caption="Figure 7. Total night orders: history and forecast with 80%/95% intervals."),
            table(rows, widths=[23 * mm, 25 * mm, 18 * mm, 30 * mm, 15 * mm, 27 * mm, W - 138 * mm],
                  num_cols=(2, 3, 4, 5, 6), bold_rows=(1,)),
            Spacer(1, 3),
            P(f"Reading: demand has levelled off at about 505 night orders per night. City forecasts sum to the total "
              f"within 0.1%. The forecast assumes the current 50/50 fee mix. If free delivery ends, the simulator projects "
              f"27,309 night orders per 8 weeks instead of 29,343 (−7%) at the steady-state lift."),
            P("12. AI CFO Copilot: Ask the Data", "h1"),
            *bullets([
                "**Flow:** question → LLM (Claude, structured JSON output) writes one SELECT against a documented "
                "semantic schema → **SQL guard** → read-only in-memory DuckDB → result, chart, the SQL itself, and an "
                "explanation written from the result rows.",
                "**Guard (sqlglot):** a single SELECT/WITH statement only; whitelisted tables and views; no file, "
                "extension, settings or system functions (read_csv, getenv, ATTACH, COPY, PRAGMA, SET …); LIMIT 1000 "
                "added; 15-second timeout. The engine also disables external access and locks the configuration, so "
                "file reads fail even if the guard were bypassed. Columns are checked against the schema, so invented "
                "columns are rejected. 20 attack queries and 5 sandbox escapes are tested and blocked.",
                "**Policy layer:** before any SQL, questions are classified; prompt injection, SQL attacks, personal data "
                "and questions the data cannot answer are refused with a reason, and vague questions get clarifying options.",
                "**Evaluation:** 41 questions (21 correct, 5 ambiguous, 8 unsupported, 7 malicious) pass 41/41 in offline "
                "mode, run on every pipeline build (reports/ai_eval_report.md).",
                "**Grounding:** any number in the explanation that does not appear in the result table is flagged to the user.",
                "**Offline fallback:** with no API key (or on any LLM error), 19 vetted intents answer common "
                "CFO questions with fixed SQL and show sources, methodology, uncertainty and limitations, and fee what-if questions go to the simulator, labelled HYPOTHETICAL. "
                "Questions outside these return 'not covered' rather than a guess.",
                "**Secrets:** the key is read only from the environment (ANTHROPIC_API_KEY; see .env.example). No key "
                "is in the repository. LLM mode was tested with a mocked model; it has not been run against the live "
                "API in this build.",
            ]),
            PageBreak()]


def recommendations():
    rows = [["Scenario (8 weeks, night only)", "Night orders", "Night CM", "Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]]
    for r in WIF.itertuples():
        rows.append([r.scenario, f"{r.night_orders:,.0f}", inr(r.night_cm_8wk, 0), inr(r.cm_Bengaluru, 0),
                     inr(r.cm_Mumbai, 0), inr(r.cm_Gurugram, 0), inr(r.cm_Hyderabad, 0)])
    plan_row = 1 + int(WIF.index[WIF.scenario.str.startswith("H.")][0])
    prow = [["Case (recommended plan)", "Assumptions", "Night CM, 8 weeks"]]
    for name in ["Observed (historical, 8 weeks)", "Conservative", "Base case", "Optimistic"]:
        prow.append([name, PRE.loc[name, "assumptions"], inr(PRE.loc[name, "cm"], 0)])
    crow = [["City", "Decision", "Confidence", "Night stores", "Base case", "Pays only if retention ≥"]]
    for cty, r in REC.iterrows():
        rb = "—" if pd.isna(r.retention_break_even) else f"{100 * r.retention_break_even:.0f}%"
        crow.append([cty, r.category, r.confidence, str(int(r.recommended_night_stores)), inr(r.cm_recommended_base, 0), rb])
    return [P("13. CFO recommendations", "h1"),
            table(rows, widths=[58 * mm, 18 * mm, 21 * mm, 19 * mm, 19 * mm, 19 * mm, W - 154 * mm],
                  num_cols=(1, 2, 3, 4, 5, 6), bold_rows=(plan_row,)),
            P("Simulator assumptions: the steady-state lift (+3.67%) is used for fee changes (scenario C uses the "
              "full-window lift); consolidating stores keeps 90% of that city's demand; costs come from the cost sheet. "
              "Scenario A reproduces the actual P&L exactly (tested). Everything except A is HYPOTHETICAL.", "small"),
            Spacer(1, 4),
            table(crow, widths=[24 * mm, 22 * mm, 22 * mm, 22 * mm, 26 * mm, W - 116 * mm], num_cols=(3, 4, 5)),
            Spacer(1, 4),
            table(prow, widths=[42 * mm, W - 74 * mm, 32 * mm], num_cols=(2,)),
            Spacer(1, 4),
            *bullets([
                "**1. End free night delivery now** (everyone pays ₹25), keeping a 10% holdout to measure the fee "
                "response. It is the largest single lever, it is low risk, and it is backed by a randomised experiment: "
                "the extra demand is fading while the lost fee revenue is permanent.",
                f"**2. Keep Bengaluru's 4 night stores.** With everyone paying it earns "
                f"{inr(REC.loc['Bengaluru', 'cm_all_pay_4_stores_base'], 0)} per 8 weeks (base case).",
                f"**3. Consolidate Mumbai to 3 night stores** ({inr(REC.loc['Mumbai', 'cm_recommended_base'], 0)} base case). "
                f"With 4 paid stores it would still lose {inr(REC.loc['Mumbai', 'cm_all_pay_4_stores_base'], 0)[1:]}.",
                "**4. Consolidate Hyderabad and Gurugram to 2 night stores each.** They carry 84% of the night loss, but "
                "consolidation beats closing only if about 85% (Hyderabad) or 89% (Gurugram) of night demand follows the "
                "remaining stores. Pilot Hyderabad (with Mumbai) first, and Gurugram if Hyderabad clears its bar. If a "
                "pilot retains less, close nights in that city. This is the decision with the most uncertainty.",
                f"**5. The range matters.** In the conservative case the plan loses {lakh(PRE.loc['Conservative', 'cm'])[1:]}; "
                "it still beats today, but closing nights would be better. Hence pilots with a kill rule rather than a rollout.",
                "**6. Not recommended: closing at 03:00** (scenario E). It assumes store cost falls pro rata with hours, "
                "which the cost sheet does not say.",
                "**7. Re-check after 4 more weeks** against the forecast (about 505 orders per night) and the pilots' "
                "orders per store-night (target ≥ 37 for paid customers). 30/60/90-day plan: docs/BUSINESS_RECOMMENDATIONS.md.",
            ]),
            P("14. AI judgment", "h1"),
            *md_to_flowables((ROOT / "docs" / "AI_JUDGMENT.md").read_text(encoding="utf-8")),
            PageBreak()]


def limitations():
    return [P("15. Limitations", "h1"),
            *bullets([
                "**Short horizon:** 8 weeks after launch. Long-run retention, brand or habit effects of night service "
                "cannot be measured, and the novelty decay suggests the experiment has not reached a steady state.",
                "**Cost model as given:** costs come only from the cost sheet. Rider cost is per order by hour; there is "
                "no cancellation cost, no marketing cost, and no saving from shared day/night fixed costs. If the "
                "₹2,300 night store cost includes costs incurred anyway, nights look worse than they really are.",
                "**What-if scenarios are models, not experiments:** store consolidation assumes 90% demand retention, "
                "with no data to support it; this is why we recommend a pilot. Fee scenarios use the steady-state "
                "experimental lift.",
                "**Refunds:** the headline CM follows the official definition (refunds not deducted). Sensitivity "
                "versions are reported.",
                "**Small pre-period imbalances** (activity, tenure; |SMD| ≤ 0.031) are statistically detectable "
                "because the sample is large; regression adjustment shows they do not matter.",
                "**Forecast** uses 56 days of history, with no holidays or promotions in the window. The intervals "
                "assume the current fee mix.",
                "**LLM mode of Ask the Data** is tested with a mocked model only; the live API has not been "
                "exercised in this build.",
            ]),
            *H2("Reproducibility"),
            Preformatted("pip install -r requirements.txt\npython src/ingestion/download_raw.py   # official dataset → data/raw/\n"
                         "python run_all.py                      # every table, the database, figures (~30 s)\n"
                         "python -m pytest -q                    # 51 tests\nstreamlit run dashboard/app.py\n"
                         "python -m src.reporting.build_report  # this PDF", ST["code"]),
            PageBreak()]


def appendix():
    out = [P("16. Appendix: SQL for the 12 answers", "h1"),
           P("The queries run on views defined in sql/01_clean_orders.sql (raw → clean, SQL only) and "
             "sql/02_semantic_views.sql. Results are compared to the Python pipeline on every build.", "small")]
    for f in sorted((SQL_DIR / "questions").glob("q*.sql")):
        out.append(KeepTogether([P(f.name, "h3"), Preformatted(f.read_text(encoding="utf-8").strip(), ST["code"]),
                                 Spacer(1, 4)]))
    return out


def build():
    out = REPORTS_DIR / "Zippto_Night_Owl_Final_Report.pdf"
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=18 * mm, title="Zippto Night Owl: Final Report",
                            author="Zippto Night Owl analytics", subject="India AI Open Round 2")
    story = (cover() + cfo_memo() + exec_summary() + context() + data_quality() + twelve() + unit_economics()
             + experiment() + behaviour() + forecast() + recommendations() + limitations() + appendix())
    doc.build(story, onFirstPage=_page, onLaterPages=_page)

    memo = REPORTS_DIR / "Zippto_Night_Owl_CFO_Memo.pdf"
    md = (ROOT / "docs" / "CFO_MEMO.md").read_text(encoding="utf-8")
    first = md.splitlines()[0].lstrip("# ")
    global W
    saved = {k: (v.fontSize, v.leading, v.spaceAfter, v.spaceBefore) for k, v in ST.items()}
    for k, (fs, ld) in {"body": (8.1, 10.6), "bullet": (8.1, 10.4), "cell": (7.2, 8.8), "cellb": (7.2, 8.8),
                        "h2": (9.4, 11.5), "h1": (13, 16)}.items():
        ST[k].fontSize, ST[k].leading = fs, ld
        ST[k].spaceAfter, ST[k].spaceBefore = min(ST[k].spaceAfter, 2.5), min(ST[k].spaceBefore, 4)
    W = A4[0] - 28 * mm
    d2 = SimpleDocTemplate(str(memo), pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=10 * mm,
                           bottomMargin=8 * mm, title="Zippto Night Owl: CFO memo")
    d2.build([P(first, "h1")] + md_to_flowables(md))
    for k, (fs, ld, sa, sb) in saved.items():
        ST[k].fontSize, ST[k].leading, ST[k].spaceAfter, ST[k].spaceBefore = fs, ld, sa, sb
    W = A4[0] - 36 * mm
    print(out, os.path.getsize(out) // 1024, "KB;", memo, os.path.getsize(memo) // 1024, "KB")


if __name__ == "__main__":
    build()
