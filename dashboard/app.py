"""Zippto Night Owl - interactive analytics dashboard (Streamlit + Plotly).

Run locally:  streamlit run dashboard/app.py
All KPIs come from src.metrics.core on the validated order-level table in dashboard/data,
which is reconciled against the SQL answers (tests/test_dashboard_reconciliation.py).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.metrics.core import Filters, apply_filters, kpis, pnl_by  # noqa: E402

DATA = ROOT / "dashboard" / "data"

# ----------------------------------------------------------------------------- design tokens
S = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
CITY_COLOR = {"Bengaluru": S[0], "Mumbai": S[1], "Gurugram": S[2], "Hyderabad": S[3]}
PERIOD_COLOR = {"Night": S[0], "Day": S[1]}
GROUP_COLOR = {"free_delivery": S[0], "control": S[1]}
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
NEG, POS, MID = "#dc3c3d", "#257de0", "#efefef"
DIVERGING = [[0, "#b8292a"], [0.25, "#ec8a8a"], [0.5, MID], [0.75, "#84b9f3"], [1, "#1757ac"]]
CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]

st.set_page_config(page_title="Zippto Night Owl", page_icon="🦉", layout="wide")
st.markdown("""
<style>
  .block-container {padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1500px;}
  h1, h2, h3 {font-family: system-ui, -apple-system, "Segoe UI", sans-serif; letter-spacing: -0.01em;}
  .kpi {background: #ffffff; border: 1px solid rgba(11,11,11,0.10); border-radius: 12px; padding: 14px 16px 12px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.04); height: 100%;}
  .kpi .lbl {font-size: 0.78rem; color: #666666; text-transform: uppercase; letter-spacing: 0.04em; font-weight: 600;}
  .kpi .val {font-size: 1.55rem; font-weight: 700; color: #191919; margin-top: 2px; line-height: 1.2;}
  .kpi .sub {font-size: 0.78rem; color: #666666; margin-top: 2px;}
  .kpi .neg {color: #b8292a;} .kpi .pos {color: #006c10;}
  .callout {border-left: 4px solid #257de0; background: #f3f8fe; padding: 12px 16px; border-radius: 6px; margin: 6px 0 14px;}
  .callout.warn {border-left-color: #dc3c3d; background: #fdf3f3;}
  .badge {display:inline-block; padding: 2px 10px; border-radius: 999px; font-size: 0.75rem; font-weight: 700;}
  .badge.llm {background:#e6f0fc; color:#1757ac;} .badge.off {background:#efefef; color:#383838;}
  .badge.sim {background:#fff4db; color:#7a5200;}
  .small {font-size: 0.82rem; color: #666666;}
  [data-testid="stSidebar"] {background: #f9f9f9;}
</style>""", unsafe_allow_html=True)


# ----------------------------------------------------------------------------- data
@st.cache_data(show_spinner="Loading validated data ...")
def load():
    o = pd.read_parquet(DATA / "orders.parquet")
    for c in ["store_id", "city", "hour_band", "period", "experiment_group", "promo_code", "signup_cohort"]:
        o[c] = o[c].astype(str)
    sn = pd.read_parquet(DATA / "store_nights.parquet")
    u = pd.read_parquet(DATA / "experiment_users.parquet")
    panel = pd.read_parquet(DATA / "experiment_weekly_panel.parquet")
    seg = pd.read_parquet(DATA / "night_segments.parquet")
    snp = pd.read_parquet(DATA / "store_night_pnl.parquet")
    return o, sn, u, panel, seg, snp


@st.cache_data
def table(name):
    p = DATA / name
    return json.loads(p.read_text()) if name.endswith(".json") else pd.read_csv(p)


orders, store_nights, users, panel, segments, sn_pnl = load()


def layout(fig, h=360, title=None, ytitle=None, xtitle=None, legend=True):
    fig.update_layout(
        height=h, margin=dict(l=10, r=10, t=40 if title else 14, b=10), title=dict(text=title, font=dict(size=15, color=INK)),
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff", font=dict(family="system-ui, Segoe UI, sans-serif", color=INK2, size=12),
        showlegend=legend, legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1, font=dict(color=INK2), bgcolor="rgba(255,255,255,0)"),
        hoverlabel=dict(bgcolor="#ffffff", font_color=INK, bordercolor=AXIS), bargap=0.28)
    fig.update_xaxes(showgrid=False, linecolor=AXIS, title=xtitle, tickfont=dict(color=INK2))
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=AXIS, title=ytitle, tickfont=dict(color=INK2))
    return fig


def bar(df, x, y, color=None, cmap=None, h=340, title=None, ytitle=None, xtitle=None, text_fmt=None, orient="v", barmode="group"):
    fig = go.Figure()
    groups = [None] if color is None else list(dict.fromkeys(df[color]))
    for g in groups:
        d = df if g is None else df[df[color] == g]
        col = (cmap or {}).get(g, S[0]) if g is not None else S[0]
        txt = d[y].map(text_fmt) if text_fmt else None
        kw = dict(x=d[x], y=d[y]) if orient == "v" else dict(y=d[x], x=d[y], orientation="h")
        fig.add_trace(go.Bar(**kw, name=str(g) if g is not None else y, marker=dict(color=col, line=dict(color="#ffffff", width=2)),
                             text=txt, textposition="outside", cliponaxis=False, textfont=dict(color=INK),
                             hovertemplate=f"%{{{'x' if orient == 'v' else 'y'}}}<br>{y}: %{{{'y' if orient == 'v' else 'x'}:,.2f}}<extra>{g or ''}</extra>"))
    fig.update_layout(barmode=barmode)
    return layout(fig, h, title, ytitle, xtitle, legend=color is not None)


def signed_bar(df, x, y, h=320, title=None, ytitle=None, orient="v"):
    cols = [POS if v >= 0 else NEG for v in df[y]]
    kw = dict(x=df[x], y=df[y]) if orient == "v" else dict(y=df[x], x=df[y], orientation="h")
    big = df[y].abs().max() >= 1000
    labels = ([f"{v:,.0f}" if big else f"{v:,.2f}" for v in df[y]]) if len(df) <= 12 else None
    fig = go.Figure(go.Bar(**kw, marker=dict(color=cols, line=dict(color="#ffffff", width=2)),
                           text=labels, textposition="outside", cliponaxis=False, textfont=dict(color=INK),
                           hovertemplate="%{x}<br>%{y:,.2f}<extra></extra>" if orient == "v" else "%{y}<br>%{x:,.2f}<extra></extra>"))
    return layout(fig, h, title, ytitle, legend=False)


def _pretty_sql(sql):
    try:
        import sqlglot
        return sqlglot.transpile(sql, read="duckdb", write="duckdb", pretty=True)[0]
    except Exception:
        return sql


def inr(x, d=0):
    if pd.isna(x):
        return "-"
    a = abs(x)
    s = f"{a / 1e7:,.2f} Cr" if a >= 1e7 else f"{a / 1e5:,.2f} L" if a >= 1e5 else f"{a:,.{d}f}"
    return ("-" if x < 0 else "") + "₹" + s


def kpi_card(col, label, value, sub="", tone=None):
    cls = f"val {tone}" if tone else "val"
    col.markdown(f'<div class="kpi"><div class="lbl">{label}</div><div class="{cls}">{value}</div>'
                 f'<div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def kpi_row(k):
    c = st.columns(5) + []
    kpi_card(c[0], "Orders", f"{k['orders']:,}", f"{k['customers']:,} customers")
    kpi_card(c[1], "GMV", inr(k["gmv"]), f"net of refunds {inr(k['net_gmv'])}")
    kpi_card(c[2], "Net revenue", inr(k["net_revenue"]), "22% × (GMV−disc) + fee")
    kpi_card(c[3], "AOV", inr(k["aov"], 2), "GMV per order")
    kpi_card(c[4], "Contribution margin", inr(k["cm"]), "after store cost", "neg" if k["cm"] < 0 else "pos")
    st.markdown('<div style="height:10px"></div>', unsafe_allow_html=True)
    c = [None] * 5 + st.columns(4)
    kpi_card(c[5], "Margin / order", inr(k["cm_per_order"], 2), "CM per order", "neg" if k["cm_per_order"] < 0 else "pos")
    kpi_card(c[6], "Night share", f"{100 * k['night_share']:.2f}%", f"{k['night_orders']:,} night orders")
    kpi_card(c[7], "Night repeat rate", "-" if pd.isna(k["repeat_rate"]) else f"{100 * k['repeat_rate']:.2f}%",
             f"of {k['night_customers']:,} night customers")
    kpi_card(c[8], "On-time", f"{100 * k['on_time']:.2f}%", "delivered ≤ promised")


def download(df, name, label="Download CSV"):
    st.download_button(label, df.to_csv(index=False).encode("utf-8"), file_name=name, mime="text/csv", key=f"dl_{name}")


# ----------------------------------------------------------------------------- sidebar
PAGES = ["CFO Control Tower", "Executive Overview", "Night vs Day", "City Profitability", "Profitability Intelligence",
         "Hourly Unit Economics", "Customer Behaviour & Retention", "Customer Intelligence", "Delivery Performance",
         "Experiment Analysis", "What-if Simulator", "Demand Forecast", "Data Quality", "Metric Definitions",
         "Ask the Data (AI)"]
# pages built from validated pipeline outputs only: the sidebar order filters do not apply to them
UNFILTERED = ("CFO Control Tower", "Profitability Intelligence", "Customer Intelligence", "Experiment Analysis",
              "What-if Simulator", "Demand Forecast", "Data Quality", "Metric Definitions", "Ask the Data (AI)")
with st.sidebar:
    st.markdown("### 🦉 Zippto Night Owl")
    st.caption("Are late-night orders making or losing money?")
    _qp = st.query_params.get("page")
    _norm = lambda t: t.lower().replace("-", " ").replace("&", "").strip()
    _idx = next((i for i, p in enumerate(PAGES) if _qp and _norm(p).startswith(_norm(_qp))), 0)
    page = st.radio("Page", PAGES, index=_idx, label_visibility="collapsed")
    st.divider()
    st.markdown("**Filters**")
    since = st.toggle("Since launch only (28 Sep 2026 →)", value=True,
                      help="Official definition: orders on/after 28-Sep-2026 00:00 IST. Turn off to include weeks 1-8.")
    f_city = st.multiselect("City", CITIES)
    dmin, dmax = orders.order_date.min().date(), orders.order_date.max().date()
    dr = st.date_input("Date range (IST)", (dmin, dmax), min_value=dmin, max_value=dmax)
    f_week = st.multiselect("Week", list(range(1, 17)), help="Week 1 starts Mon 3-Aug-2026; launch = week 9")
    f_band = st.multiselect("Hour band", sorted(orders.hour_band.unique()))
    f_period = st.multiselect("Night / Day", ["Night", "Day"])
    f_group = st.multiselect("Experiment group", ["free_delivery", "control"])
    store_opts = sorted(orders.store_id.unique() if not f_city else orders[orders.city.isin(f_city)].store_id.unique())
    f_store = st.multiselect("Store", store_opts)
    f_cohort = st.multiselect("Customer cohort (tenure at launch)", ["<3m", "3-6m", "6-12m", "12m+"])
    st.caption("Night = 00:00–03:59 IST. Amounts in INR. ₹1 L = 100,000; ₹1 Cr = 10,000,000.")
    st.divider()
    try:
        _bi, _vr = table("build_info.json"), table("validation_report.json")
        st.caption(f"**Data through {_bi['data_through']}** (from {_bi['data_from']}) · built {_bi['built_at_utc']} · "
                   f"validation {_vr['passed']}/{_vr['checks']} checks pass")
    except Exception:
        st.caption("Data freshness unavailable (build_info.json missing).")
    for _f, _lbl in [("Zippto_Night_Owl_CFO_Memo.pdf", "CFO memo (PDF)"), ("Zippto_Night_Owl_Final_Report.pdf", "Final report (PDF)")]:
        if (DATA / _f).exists():
            st.download_button(_lbl, (DATA / _f).read_bytes(), file_name=_f, mime="application/pdf", key=f"pdf_{_f}",
                               width="stretch")

d_from, d_to = (dr if isinstance(dr, (list, tuple)) and len(dr) == 2 else (dmin, dmax))
F = Filters(cities=f_city or None, date_from=pd.Timestamp(d_from), date_to=pd.Timestamp(d_to), weeks=f_week or None,
            hour_bands=f_band or None, periods=f_period or None, groups=f_group or None, stores=f_store or None,
            cohorts=f_cohort or None, post_launch_only=since)
O = apply_filters(orders, F)
if O.empty and page not in UNFILTERED:
    st.warning("No orders match the current filters. Widen the date range or clear a filter in the sidebar.")
    st.stop()


def active_filters():
    parts = [f"{k}: {', '.join(map(str, v))}" for k, v in
             [("City", f_city), ("Week", f_week), ("Band", f_band), ("Period", f_period), ("Group", f_group),
              ("Store", f_store), ("Cohort", f_cohort)] if v]
    parts.append("since launch" if since else "all 16 weeks")
    return " · ".join(parts)


# ============================================================================= pages
def _render_page():
    if page == "CFO Control Tower":
        st.title("CFO Control Tower")
        ans, rec, pr = table("answers.json"), table("city_recommendations.csv"), table("whatif_presets.csv")
        sbe, ex, fsum = table("intel_store_breakeven.csv"), table("experiment_summary.json"), table("forecast_summary.json")
        bi = table("build_info.json")
        st.caption(f"Validated pipeline outputs, since launch (28 Sep - 22 Nov 2026) · data through {bi['data_through']} · "
                   "sidebar filters do not apply · every figure is labelled OBSERVED, CAUSAL, FORECAST or HYPOTHETICAL")
        prs = pr.set_index("scenario")
        nov = ex["novelty_early_vs_late"]
        ft = fsum["Total"]
        below = int((sbe.avg_orders_per_night < sbe.break_even_orders).sum())
        below_paid = int((sbe.avg_orders_per_night < sbe.break_even_orders_if_all_paid).sum())
        c = st.columns(6)
        kpi_card(c[0], "Night CM · 8 weeks", inr(ans["q06_cm_total_night"]), f"OBSERVED · {inr(ans['q06_cm_per_order_night'], 2)} per order", "neg")
        kpi_card(c[1], "Day CM per order", inr(ans["q06_cm_per_order_day"], 2), "OBSERVED · no fixed cost by day", "pos")
        kpi_card(c[2], "Night stores below break-even", f"{below} / {len(sbe)}", f"OBSERVED · {below_paid} even if all paid ₹25", "neg")
        kpi_card(c[3], "Free-delivery lift", f"+{ans['q12_lift_pct']:.1f}%",
                 f"CAUSAL · wk 9–10 {nov['lift_weeks_9_10_pct']:.0f}% → wk 15–16 {nov['lift_weeks_15_16_pct']:.1f}%")
        kpi_card(c[4], "Night orders · next 28 nights", f"{ft['forecast_28d_total']:,.0f}",
                 f"FORECAST · backtest WAPE {100 * ft['scores'][ft['best_model']]['WAPE']:.1f}%")
        kpi_card(c[5], "Recommended plan · 8 weeks", inr(prs.loc["Base case", "cm"]),
                 f"HYPOTHETICAL · {inr(prs.loc['Conservative', 'cm'])} to {inr(prs.loc['Optimistic', 'cm'])}",
                 "pos" if prs.loc["Base case", "cm"] > 0 else "neg")
        st.markdown("")
        st.markdown('<div class="callout warn"><b>Bottom line.</b> Nights lose money because a fixed ₹2,300 store-night is spread over too '
                    'few orders, and free delivery adds orders whose margin does not cover the waived fee. Stop the blanket waiver, '
                    'charge ₹25, and run fewer night stores where volume is thin. Pilot the consolidations before rolling them out: '
                    'the plan only pays if most night demand follows the remaining stores.</div>', unsafe_allow_html=True)

        st.subheader("City decisions")
        ICON = {"Expand": "▲ Expand", "Maintain": "● Maintain", "Optimize": "◆ Optimize", "Restrict": "▼ Restrict"}
        cc = st.columns(4)
        for col, r in zip(cc, rec.set_index("city").reindex(CITIES).reset_index().itertuples()):
            tone = {"Expand": "pos", "Maintain": "pos", "Restrict": "neg"}.get(r.category)
            kpi_card(col, r.city, ICON.get(r.category, r.category),
                     f"{r.confidence} confidence · {int(r.recommended_night_stores)} night stores · base {inr(r.cm_recommended_base)}", tone)
            with col.expander("Action, evidence, assumptions"):
                st.markdown(f"**Action.** {r.action}\n\n**Evidence.** {r.evidence}\n\n**Assumptions.** {r.assumptions}")
                if not pd.isna(r.retention_break_even):
                    st.caption(f"Break-even demand retention after consolidation: {100 * r.retention_break_even:.0f}% "
                               "(base case assumes 90%).")
        st.caption("Rules: Expand = paid 4-store P&L profitable in base and conservative cases with utilisation ≥ 110% of paid break-even; "
                   "Maintain = profitable in base case with 4 stores; Optimize = the smallest consolidation that is profitable in the base "
                   "case; Restrict = nothing is. Confidence = agreement of the three cases, Low if the needed retention is within 5 pp of "
                   "the assumed 90%.")
        download(rec, "city_recommendations.csv", "Download recommendations (CSV)")

        c1, c2 = st.columns(2)
        sb = sbe.sort_values(["city", "store_id"])
        fig = go.Figure()
        for cty in CITIES:
            d = sb[sb.city == cty]
            fig.add_trace(go.Bar(x=d.store_id, y=d.avg_orders_per_night, name=cty, marker=dict(color=CITY_COLOR[cty], line=dict(color="#fff", width=2)),
                                 hovertemplate="%{x}<br>%{y:.1f} orders per night<extra>" + cty + "</extra>"))
        fig.add_trace(go.Scatter(x=sb.store_id, y=sb.break_even_orders, name="Break-even (today's mix)", mode="markers",
                                 marker=dict(symbol="line-ew-open", size=16, color=NEG, line=dict(width=2)),
                                 hovertemplate="%{x}<br>break-even %{y:.1f}<extra></extra>"))
        fig.add_trace(go.Scatter(x=sb.store_id, y=sb.break_even_orders_if_all_paid, name="Break-even if all paid ₹25", mode="markers",
                                 marker=dict(symbol="line-ew-open", size=16, color=INK, line=dict(width=2)),
                                 hovertemplate="%{x}<br>paid break-even %{y:.1f}<extra></extra>"))
        fig = layout(fig, 380, "OBSERVED: orders per store-night vs break-even", "orders per night")
        fig.update_layout(legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="left", x=0), margin=dict(b=90))
        c1.plotly_chart(fig, width="stretch")
        fig = go.Figure(go.Bar(x=pr.scenario, y=pr.cm, marker=dict(color=[INK2 if k == "OBSERVED" else (POS if v >= 0 else NEG)
                                                                        for k, v in zip(pr.kind, pr.cm)], line=dict(color="#fff", width=2)),
                               text=[inr(v) for v in pr.cm], textposition="outside", cliponaxis=False, textfont=dict(color=INK),
                               customdata=pr.assumptions, hovertemplate="%{x}<br>₹%{y:,.0f}<br>%{customdata}<extra></extra>"))
        fig.add_hline(y=0, line_color=AXIS)
        c2.plotly_chart(layout(fig, 380, "HYPOTHETICAL: recommended plan, 8-week night CM by scenario", "₹", legend=False), width="stretch")

        c3, c4 = st.columns(2)
        w = pd.DataFrame(ex["weekly"])
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=list(w.week_num) + list(w.week_num[::-1]), y=list(w.rel_lift_ci_high) + list(w.rel_lift_ci_low[::-1]),
                                 fill="toself", fillcolor="rgba(37,125,224,0.15)", line=dict(width=0), mode="lines", name="95% CI", hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=w.week_num, y=w.rel_lift_pct, mode="lines+markers", name="Weekly lift", line=dict(color=S[0], width=2),
                                 marker=dict(size=8, line=dict(color="#fff", width=2)), hovertemplate="Week %{x}<br>%{y:.1f}%<extra></extra>"))
        fig.add_hline(y=0, line_color=AXIS)
        c3.plotly_chart(layout(fig, 300, "CAUSAL: lift in night orders from free delivery, by week", "% vs control", "week"), width="stretch")
        fc, hist = table("forecast_28d.csv"), table("forecast_history.csv")
        f, h = fc[fc.series == "Total"], hist[hist.series == "Total"].tail(28)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=list(f.date) + list(f.date[::-1]), y=list(f.hi95) + list(f.lo95[::-1]), fill="toself",
                                 fillcolor="rgba(37,125,224,0.12)", line=dict(width=0), mode="lines", name="95% interval", hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=h.date, y=h.actual, name="Actual", mode="lines", line=dict(color=INK2, width=2)))
        fig.add_trace(go.Scatter(x=f.date, y=f.forecast, name="Forecast", mode="lines", line=dict(color=S[0], width=2, dash="dash")))
        c4.plotly_chart(layout(fig, 300, "FORECAST: night orders per night, all cities", "orders", "date"), width="stretch")

        st.subheader("Evidence and confidence")
        ev = pd.DataFrame([
            dict(finding="Night orders lose money; day orders make money", evidence="OBSERVED: full cleaned data, SQL = pandas",
                 confidence="High", caveat="Day carries no fixed store cost in the cost sheet: incremental economics"),
            dict(finding="Free delivery raises night orders but lowers margin per assigned user", evidence="CAUSAL: randomised, ITT, Welch + Holm",
                 confidence="High", caveat="8 weeks only"),
            dict(finding="The lift is a novelty effect, not a habit", evidence="CAUSAL by week + trend test",
                 confidence="High", caveat="Persistence after week 16 unobserved"),
            dict(finding=f"{below} of {len(sbe)} night stores are below break-even", evidence="OBSERVED", confidence="High",
                 caveat="Assumes constant variable margin per order"),
            dict(finding="Next 28 nights ≈ " + f"{ft['forecast_28d_total']:,.0f} orders", evidence="FORECAST: backtested, intervals checked",
                 confidence="Medium", caveat="Assumes pricing and network unchanged"),
            dict(finding="Recommended plan turns nights positive", evidence="HYPOTHETICAL: simulator, 3 cases",
                 confidence="Low–Medium", caveat="Negative in the conservative case; demand retention after consolidation untested"),
        ])
        st.dataframe(ev, hide_index=True, width="stretch")

        st.subheader("Risks and next actions")
        r1, r2 = st.columns(2)
        rb = rec.set_index("city").retention_break_even
        r1.markdown("**Risks**\n"
                    f"* **Consolidation may lose demand.** Gurugram needs ≥{100 * rb['Gurugram']:.0f}% and Hyderabad ≥{100 * rb['Hyderabad']:.0f}% "
                    "of night demand to follow the remaining stores; the base case assumes 90%.\n"
                    "* **Fees above ₹25 were never tested.** The simulator extrapolates linearly beyond ₹25.\n"
                    "* **Planning on the full-window lift overstates demand.** Use the steady-state lift (+3.7%), not +14.9%.\n"
                    "* **Fewer stores means longer trips.** Capacity and delivery distance are not modelled; watch the 15-minute promise "
                    f"(night on-time today {ans['q05_on_time_night_pct']:.1f}%).\n"
                    "* **Day economics are incremental.** The cost sheet assigns no fixed cost to daytime.")
        r2.markdown("**Next 30 / 60 / 90 days**\n"
                    "* **30 days:** end the blanket free-delivery waiver (keep a 10% holdout to measure the fee response); charge ₹25 everywhere.\n"
                    "* **60 days:** pilot 2-store nights in Hyderabad and Gurugram, and 3 in Mumbai; track retained orders vs the break-even "
                    "retention, on-time %, and orders per store-night against the paid break-even (≈37).\n"
                    "* **90 days:** roll out where retention clears break-even; test a ₹35 fee in one city; re-forecast with the new network.")
        q = st.columns(4)
        vr = table("validation_report.json")
        kpi_card(q[0], "Data validation", f"{vr['passed']}/{vr['checks']}", "checks pass")
        kpi_card(q[1], "SQL vs pandas", "reconciled", "12 answers, 2 implementations")
        try:
            pv = pd.DataFrame(table("powerbi_validation_results.json"))
            kpi_card(q[2], "Power BI measures", f"{(pv.status == 'PASS').sum()}/{len(pv)}", "DAX logic emulated vs SQL/Python")
        except Exception:
            kpi_card(q[2], "Power BI measures", "-", "validation not found")
        try:
            ae = table("ai_eval_results.json")
            kpi_card(q[3], "AI copilot evaluation", f"{ae['n_passed']}/{ae['n_cases']}", f"{ae['n_attacks_blocked']}/{ae['n_attacks']} SQL attacks blocked")
        except Exception:
            kpi_card(q[3], "AI copilot evaluation", "-", "results not found")

    elif page == "Executive Overview":
        st.title("Executive Overview")
        st.caption(f"Cleaned delivered orders · {active_filters()}")
        k = kpis(O, store_nights, F)
        kpi_row(k)
        st.markdown("")
        _rec = table("city_recommendations.csv").set_index("city")
        _plan = "; ".join(f"{c}: {_rec.loc[c, 'category'].lower()}, {int(_rec.loc[c, 'recommended_night_stores'])} night stores"
                          for c in CITIES)
        st.markdown('<div class="callout warn"><b>Decision:</b> Night delivery loses money today: '
                    '<b>−₹21.52 per night order</b> (−₹6.3 L over 8 weeks) vs <b>+₹97.17 per day order</b> '
                    '(day carries no fixed store cost in the cost sheet). End the blanket free-delivery waiver, charge ₹25 everywhere, '
                    f'and right-size the night network ({_plan}). Modelled base case: <b>{inr(_rec.cm_recommended_base.sum())}</b> per '
                    f'8 weeks; conservative case {inr(_rec.cm_recommended_conservative.sum())} (HYPOTHETICAL: pilot first). '
                    '<span class="small">(Figures shown for the unfiltered since-launch view; see CFO Control Tower.)</span></div>',
                    unsafe_allow_html=True)
        c1, c2 = st.columns([1, 1])
        pp = pnl_by(O, ["period"])
        pp["cm_full"] = pp["cm"]  # allocated store cost already in cm; zero-order nights: none
        c1.plotly_chart(signed_bar(pp, "period", "cm_per_order", title="Contribution margin per order (₹)", ytitle="₹ per order"),
                        width="stretch")
        cn = pnl_by(O[O.is_night], ["city"]).sort_values("cm_per_order")
        if not cn.empty:
            c2.plotly_chart(signed_bar(cn, "city", "cm_per_order", title="Night CM per order by city (₹)", ytitle="₹ per night order"),
                            width="stretch")
        wk = pnl_by(O, ["week_num", "period"]).sort_values("week_num")
        c3, c4 = st.columns(2)
        fig = go.Figure()
        for p in ["Day", "Night"]:
            d = wk[wk.period == p]
            fig.add_trace(go.Scatter(x=d.week_num, y=d.gmv, name=p, mode="lines+markers", line=dict(color=PERIOD_COLOR[p], width=2),
                                     marker=dict(size=8, line=dict(color="#fff", width=2)), hovertemplate="Week %{x}<br>GMV ₹%{y:,.0f}<extra>" + p + "</extra>"))
        c3.plotly_chart(layout(fig, 320, "Weekly GMV (₹)", "₹", "Week"), width="stretch")
        fig = go.Figure()
        for p in ["Day", "Night"]:
            d = wk[wk.period == p]
            fig.add_trace(go.Scatter(x=d.week_num, y=d.cm, name=p, mode="lines+markers", line=dict(color=PERIOD_COLOR[p], width=2),
                                     marker=dict(size=8, line=dict(color="#fff", width=2)), hovertemplate="Week %{x}<br>CM ₹%{y:,.0f}<extra>" + p + "</extra>"))
        fig.add_hline(y=0, line_color=AXIS)
        c4.plotly_chart(layout(fig, 320, "Weekly contribution margin (₹)", "₹", "Week"), width="stretch")
        st.markdown("**Three facts behind the decision**")
        a, b, c = st.columns(3)
        a.info("**Fixed store cost is the problem.** Night variable margin is +₹48.71/order, but each night order carries ₹70.23 "
               "of store cost. Break-even needs ~47 orders per store-night; the average is 32.7 (only 12% of store-nights clear it).")
        b.info("**Free delivery buys orders at a loss.** +14.9% night orders per assigned user (95% CI +10.0% to +19.7%), but night "
               "variable margin per user −31% and total margin per user −₹7.47. The lift fades: +32% in weeks 9–10 → +3.7% in weeks 15–16.")
        c.info("**City volume decides it.** If everyone paid ₹25 with today's 4 night stores per city (modelled), Bengaluru would make "
               f"{inr(_rec.loc['Bengaluru', 'cm_all_pay_4_stores_base'])} per 8 weeks, but Mumbai "
               f"{inr(_rec.loc['Mumbai', 'cm_all_pay_4_stores_base'])}, Gurugram {inr(_rec.loc['Gurugram', 'cm_all_pay_4_stores_base'])} "
               f"and Hyderabad {inr(_rec.loc['Hyderabad', 'cm_all_pay_4_stores_base'])}. Only fewer stores fix the last three "
               "(Hyderabad and Gurugram run at ≈23 orders per store-night vs a paid break-even of ≈37).")

    elif page == "Night vs Day":
        st.title("Night vs Day Performance")
        st.caption(active_filters())
        rows = []
        for p in ["Night", "Day"]:
            d = O[O.period == p]
            if d.empty:
                continue
            k = kpis(d)
            rows.append(dict(period=p, orders=k["orders"], aov=k["aov"], net_revenue_per_order=k["net_revenue"] / k["orders"],
                             rider_cost_per_order=k["rider_cost"] / k["orders"], store_cost_per_order=k["store_cost"] / k["orders"],
                             cm_per_order=k["cm_per_order"], on_time_pct=100 * k["on_time"], refund_rate_pct=100 * k["refund_rate"],
                             discount_pct_gmv=100 * k["discount"] / k["gmv"]))
        cmp_ = pd.DataFrame(rows)
        st.dataframe(cmp_.style.format({c: "{:,.2f}" for c in cmp_.columns if c not in ("period", "orders")} | {"orders": "{:,}"}),
                     width="stretch", hide_index=True)
        c = st.columns(4)
        for i, (m, t) in enumerate([("aov", "AOV (₹)"), ("cm_per_order", "CM per order (₹)"), ("on_time_pct", "On-time %"),
                                    ("refund_rate_pct", "Refund rate (% of GMV)")]):
            c[i].plotly_chart(bar(cmp_, "period", m, color="period", cmap=PERIOD_COLOR, h=300, title=t,
                                  text_fmt=lambda v: f"{v:,.2f}"), width="stretch")
        st.subheader("Cost decomposition per order (₹)")
        wf = table("econ_waterfall.csv")
        pick = st.segmented_control("Period", ["Night", "Day"], default="Night") or "Night"
        w = wf[wf.period == pick]
        measure = ["absolute" if s.startswith("GMV") else "total" if s.startswith("=") else "relative" for s in w.step]
        steps = w[~w.step.isin(["GMV", "- Discount", "= Net goods value"])]
        ms = ["absolute"] + ["relative" if not s.startswith("=") else "total" for s in steps.step[1:]]
        fig = go.Figure(go.Waterfall(x=steps.step, y=steps.per_order_inr, measure=ms, text=[f"{v:,.2f}" for v in steps.per_order_inr],
                                     textposition="outside", connector=dict(line=dict(color=AXIS)),
                                     increasing=dict(marker=dict(color=POS)), decreasing=dict(marker=dict(color=NEG)),
                                     totals=dict(marker=dict(color="#666666"))))
        st.plotly_chart(layout(fig, 380, f"{pick}: goods margin → contribution margin, per order (unfiltered since-launch)", "₹ per order", legend=False),
                        width="stretch")
        st.caption("Night promise is 15 minutes vs 10 by day, so night on-time % is not like-for-like. Refunds are not part of the "
                   "official CM; refund-adjusted CM: night −₹24.36 (refund reverses 22% take) / −₹34.44 (full write-off).")
        st.dataframe(table("econ_refund_sensitivity.csv").round(2), hide_index=True)

    elif page == "City Profitability":
        st.title("City Profitability")
        st.caption(active_filters())
        cp = pnl_by(O, ["city", "period"])
        c1, c2 = st.columns(2)
        n = cp[cp.period == "Night"].sort_values("cm_per_order")
        if not n.empty:
            c1.plotly_chart(signed_bar(n, "city", "cm_per_order", title="Night CM per order (₹), most negative first",
                                       ytitle="₹ per night order"), width="stretch")
        c2.plotly_chart(bar(cp, "city", "cm", color="period", cmap=PERIOD_COLOR, title="Total contribution margin (₹)", ytitle="₹"),
                        width="stretch")
        st.subheader("City P&L (drill-down)")
        show = cp[["city", "period", "orders", "gmv", "net_revenue", "rider_cost", "packaging_cost", "store_cost", "cm", "aov",
                   "cm_per_order"]]
        st.dataframe(show.style.format({c: "{:,.2f}" for c in show.columns if c not in ("city", "period", "orders")} | {"orders": "{:,}"}),
                     width="stretch", hide_index=True)
        download(show, "city_pnl.csv")
        st.subheader("Night stores: P&L and break-even")
        sp = pnl_by(O[O.is_night & O.is_post_launch], ["store_id", "city"])
        if not sp.empty:
            nights = store_nights.groupby("store_id").agg(nights=("night_date", "size"), avg_orders=("n_orders", "mean"))
            sp = sp.join(nights, on="store_id")
            sp["break_even_orders_per_night"] = 2300 / sp["variable_cm_per_order"]
            lossn = sn_pnl.groupby("store_id").night_cm.apply(lambda x: (x < 0).mean())
            sp["share_of_nights_losing"] = sp.store_id.map(lossn)
            sp = sp.sort_values("cm_per_order")
            fig = go.Figure()
            for cty in CITIES:
                d = sp[sp.city == cty]
                fig.add_trace(go.Bar(x=d.store_id, y=d.avg_orders, name=cty, marker=dict(color=CITY_COLOR[cty], line=dict(color="#fff", width=2)),
                                     hovertemplate="%{x}<br>%{y:.1f} orders/night<extra>" + cty + "</extra>"))
            fig.add_hline(y=float(sp.break_even_orders_per_night.median()), line_dash="dash", line_color=NEG,
                          annotation_text=f"break-even ≈ {sp.break_even_orders_per_night.median():.0f} orders/night",
                          annotation_font_color=INK)
            st.plotly_chart(layout(fig, 340, "Average delivered orders per store-night vs break-even", "orders per night"),
                            width="stretch")
            tbl = sp[["store_id", "city", "orders", "avg_orders", "variable_cm_per_order", "cm_per_order", "cm",
                      "break_even_orders_per_night", "share_of_nights_losing"]]
            st.dataframe(tbl.style.format({"avg_orders": "{:.1f}", "variable_cm_per_order": "{:.2f}", "cm_per_order": "{:.2f}",
                                           "cm": "{:,.0f}", "break_even_orders_per_night": "{:.1f}", "share_of_nights_losing": "{:.0%}"}),
                         width="stretch", hide_index=True)
            download(tbl, "store_night_pnl.csv")
            st.subheader("Store × night heatmap: orders per store-night")
            hm = store_nights.copy()
            if f_city:
                hm = hm[hm.city.isin(f_city)]
            piv = hm.pivot_table(index="store_id", columns="night_date", values="n_orders")
            fig = go.Figure(go.Heatmap(z=piv.values, x=[d.strftime("%d %b") for d in piv.columns], y=piv.index,
                                       colorscale=[[0, "#cce3fd"], [0.5, "#519ced"], [1, "#0e3d7e"]], colorbar=dict(title="orders"),
                                       hovertemplate="%{y} · %{x}<br>%{z} orders<extra></extra>", xgap=1, ygap=1))
            st.plotly_chart(layout(fig, 460, None, None, None, legend=False), width="stretch")

    elif page == "Profitability Intelligence":
        st.title("Profitability Intelligence")
        st.caption("Validated pipeline outputs since launch (sidebar filters do not apply). Store cost: ₹2,300 per night-enabled "
                   "store-night, spread over that night's orders.")
        intel = table("intel_summary.json")
        c = st.columns(5)
        kpi_card(c[0], "Break-even / store-night", f"{intel['break_even_orders_blended']:.1f}", f"{intel['break_even_orders_paid']:.1f} if all paid ₹25")
        kpi_card(c[1], "Marginal CM of 1 more night order", inr(intel["marginal_cm_per_extra_night_order"], 2), "store cost already sunk", "pos")
        kpi_card(c[2], "Fixed share of night cost", f"{100 * intel['night_fixed_share_of_cost']:.1f}%", "store cost / total cost")
        kpi_card(c[3], "Rider-cost cut to break even", f"{intel['rider_cost_change_needed_for_break_even_pct']:.1f}%", "alone, nothing else changed")
        kpi_card(c[4], "Night fees waived · 8 wk", inr(intel["waived_fee_8wk"]), "free-delivery arm", "neg")
        st.markdown("")
        t1, t2, t3, t4, t5, t6 = st.tabs(["City × hour", "Store × hour", "CM decomposition", "Cost structure & sensitivity",
                                          "Discount & refund leakage", "Customer value"])
        with t1:
            ch = table("intel_city_hour.csv")
            met = st.segmented_control("Metric", ["cm_po", "vcm_po", "orders_per_day"], default="cm_po", key="ch_m",
                                       format_func=lambda m: {"cm_po": "CM per order", "vcm_po": "Variable CM per order",
                                                              "orders_per_day": "Orders per day"}[m]) or "cm_po"
            piv = ch.pivot_table(index="city", columns="hour_ist", values=met).reindex(CITIES)
            div = met != "orders_per_day"
            lim = float(np.nanmax(np.abs(piv.values)))
            fig = go.Figure(go.Heatmap(z=piv.values, x=[f"{h:02d}" for h in piv.columns], y=piv.index,
                                       colorscale=DIVERGING if div else [[0, "#cce3fd"], [0.5, "#519ced"], [1, "#0e3d7e"]],
                                       zmin=-lim if div else 0, zmax=lim, zmid=0 if div else None,
                                       text=np.round(piv.values, 0), texttemplate="%{text}", textfont=dict(size=10),
                                       hovertemplate="%{y} · %{x}:00<br>%{z:,.2f}<extra></extra>", xgap=2, ygap=2))
            st.plotly_chart(layout(fig, 300, None, None, "IST hour (no orders 04:00–05:59)", legend=False).update_xaxes(type="category"), width="stretch")
            _hrs = lambda key: ", ".join("%02d:00" % h["hour_ist"] for h in intel[key])
            st.caption(f"Most profitable hours by total CM: {_hrs('most_profitable_hours_by_total_cm')}; "
                       f"by CM per order: {_hrs('most_profitable_hours_by_cm_per_order')}. "
                       f"Worst hour: {intel['worst_hour']['hour_ist']:02d}:00 ({inr(intel['worst_hour']['cm_po'], 2)} per order).")
            download(ch, "city_hour.csv")
        with t2:
            sh = table("intel_store_hour.csv")
            piv = sh.pivot_table(index="store_id", columns="hour_ist", values="cm_po")
            lim = float(np.nanmax(np.abs(piv.values)))
            fig = go.Figure(go.Heatmap(z=piv.values, x=[f"{h:02d}:00" for h in piv.columns], y=piv.index, colorscale=DIVERGING,
                                       zmin=-lim, zmax=lim, zmid=0, text=np.round(piv.values, 0), texttemplate="%{text}",
                                       textfont=dict(size=10), hovertemplate="%{y} · %{x}<br>CM ₹%{z:.2f}/order<extra></extra>", xgap=2, ygap=2))
            st.plotly_chart(layout(fig, 520, "Night CM per order by store and hour (₹)", None, None, legend=False), width="stretch")
            st.dataframe(table("intel_store_breakeven.csv").round(2), hide_index=True, width="stretch")
        with t3:
            dc = table("intel_decomposition.csv")
            st.dataframe(dc.round(2), hide_index=True, width="stretch")
            n = dc[dc.period == "Night"]
            fig = go.Figure()
            for comp, col, nm in [("net_revenue_po", S[0], "Net revenue"), ("rider_cost_po", S[1], "Rider"),
                                  ("packaging_po", S[3], "Packaging"), ("store_cost_po", S[7], "Store")]:
                fig.add_trace(go.Bar(x=n.city, y=n[comp] if comp == "net_revenue_po" else -n[comp], name=nm,
                                     marker=dict(color=col, line=dict(color="#fff", width=2))))
            fig.add_trace(go.Scatter(x=n.city, y=n.cm_po, name="CM per order", mode="markers", marker=dict(size=12, color=INK, symbol="diamond")))
            fig.update_layout(barmode="relative")
            st.plotly_chart(layout(fig, 360, "Night: revenue and costs per order (₹), costs shown negative", "₹ per order"), width="stretch")
            st.dataframe(table("intel_marginal.csv").round(2), hide_index=True, width="stretch")
        with t4:
            st.dataframe(table("intel_cost_structure.csv").round(3), hide_index=True, width="stretch")
            rs = table("intel_rider_sensitivity.csv")
            fig = go.Figure(go.Scatter(x=rs.rider_cost_change_pct, y=rs.night_cm_8wk, mode="lines+markers", line=dict(color=S[0], width=2),
                                       marker=dict(size=8), hovertemplate="rider cost %{x:+d}%<br>night CM ₹%{y:,.0f}<extra></extra>"))
            fig.add_hline(y=0, line_color=AXIS)
            st.plotly_chart(layout(fig, 320, "Delivery (rider) cost sensitivity: 8-week night CM", "₹", "rider cost change (%)", legend=False),
                            width="stretch")
            st.caption("Each point changes only the rider cost; volume and fees as observed (observed data, cost lever hypothetical).")
        with t5:
            lk = table("intel_leakage.csv")
            st.dataframe(lk.round(2), hide_index=True, width="stretch")
            st.caption("Leakage = discounts, refunds and waived fees as a share of GMV. Refunds are reported but not part of the official CM.")
        with t6:
            cv = table("intel_customer_value.csv")
            st.plotly_chart(bar(cv, "decile", "share_of_total_cm_pct", title="Share of total CM by customer decile (D10 = most valuable)",
                                ytitle="% of CM", text_fmt=lambda v: f"{v:.1f}%"), width="stretch")
            cvs = intel["customer_value"]
            st.caption(f"Top 10% of customers earn {cvs['top10_share_pct']:.1f}% of CM; {cvs['negative_cm_customers']:,} customers have "
                       f"negative CM; {cvs['night_customers_negative_night_cm_pct']:.1f}% of night customers lose money at night.")
            st.dataframe(cv.round(2), hide_index=True, width="stretch")

    elif page == "Hourly Unit Economics":
        st.title("Hourly Unit Economics")
        st.caption(active_filters())
        h = pnl_by(O, ["hour_ist"]).sort_values("hour_ist")
        c1, c2 = st.columns(2)
        c1.plotly_chart(signed_bar(h, "hour_ist", "cm_per_order", title="CM per order by IST hour (₹)", ytitle="₹ per order"),
                        width="stretch")
        c2.plotly_chart(bar(h, "hour_ist", "orders", title="Orders by IST hour", ytitle="orders", xtitle="hour"), width="stretch")
        st.subheader("Hourly contribution-margin heatmap (₹ per order)")
        hc = pnl_by(O, ["city", "hour_ist"])
        piv = hc.pivot_table(index="city", columns="hour_ist", values="cm_per_order").reindex([c for c in CITIES if c in hc.city.unique()])
        lim = float(np.nanmax(np.abs(piv.values))) if piv.size else 1
        fig = go.Figure(go.Heatmap(z=piv.values, x=[f"{c:02d}" for c in piv.columns], y=piv.index, colorscale=DIVERGING,
                                   zmin=-lim, zmax=lim, zmid=0, text=np.round(piv.values, 0), texttemplate="%{text}",
                                   textfont=dict(size=10), colorbar=dict(title="₹/order"),
                                   hovertemplate="%{y} · %{x}:00<br>CM ₹%{z:.2f}/order<extra></extra>", xgap=2, ygap=2))
        st.plotly_chart(layout(fig, 300, None, None, "IST hour", legend=False).update_xaxes(type="category"), width="stretch")
        st.subheader("Cost stack per order by hour (₹)")
        hh = h.copy()
        for c in ["net_revenue", "rider_cost", "packaging_cost", "store_cost"]:
            hh[c + "_po"] = hh[c] / hh.orders
        fig = go.Figure()
        for c, col, nm in [("rider_cost_po", S[1], "Rider"), ("packaging_cost_po", S[3], "Packaging"), ("store_cost_po", S[7], "Night store")]:
            fig.add_trace(go.Bar(x=hh.hour_ist, y=hh[c], name=nm, marker=dict(color=col, line=dict(color="#fff", width=2))))
        fig.add_trace(go.Scatter(x=hh.hour_ist, y=hh.net_revenue_po, name="Net revenue per order", mode="lines+markers",
                                 line=dict(color=INK, width=2), marker=dict(size=8)))
        fig.update_layout(barmode="stack")
        st.plotly_chart(layout(fig, 360, "Costs per order (stacked) vs net revenue per order", "₹ per order", "IST hour"),
                        width="stretch")
        st.caption("Night hours: rider ₹58 (vs ₹34 by day) plus ~₹70 of store cost against ~₹114 of net revenue. The store cost is a fixed "
                   "₹2,300 block per store-night spread over its orders, so 03:00 orders are not 'cheaper' to cut on their own: "
                   "closing an hour saves store cost only if staffing for that hour is actually removed.")
        download(h, "hourly_pnl.csv")

    elif page == "Customer Behaviour & Retention":
        st.title("Customer Behaviour & Retention")
        st.caption(active_filters())
        night = O[O.is_night & O.is_post_launch]
        k = kpis(O, store_nights, F)
        c = st.columns(4)
        kpi_card(c[0], "Night customers", f"{night.customer_id.nunique():,}")
        kpi_card(c[1], "Night repeat rate", "-" if pd.isna(k["repeat_rate"]) else f"{100 * k['repeat_rate']:.2f}%", "≥2 night orders")
        kpi_card(c[2], "Night orders / night customer", f"{len(night) / max(night.customer_id.nunique(), 1):.2f}")
        kpi_card(c[3], "Night adopters among all users", f"{100 * users.night_converted.mean():.1f}%", "of 42,000 assigned users")
        st.markdown("")
        if not night.empty:
            first = night.groupby("customer_id").week_num.min().rename("cohort")
            nw = night[["customer_id", "week_num"]].drop_duplicates().join(first, on="customer_id")
            size = first.value_counts().sort_index()
            ret = nw.groupby(["cohort", "week_num"]).customer_id.nunique().unstack().div(size, axis=0)
            fig = go.Figure(go.Heatmap(z=100 * ret.values, x=[f"W{w}" for w in ret.columns], y=[f"W{c} (n={size[c]:,})" for c in ret.index],
                                       colorscale=[[0, "#cce3fd"], [0.5, "#519ced"], [1, "#0e3d7e"]], zmin=0, zmax=100,
                                       text=[["" if np.isnan(x) else f"{x:.0f}" for x in row] for row in 100 * ret.values], texttemplate="%{text}", textfont=dict(size=10),
                                       colorbar=dict(title="% active"), xgap=2, ygap=2,
                                       hovertemplate="first night %{y}<br>%{x}: %{z:.1f}% ordered at night<extra></extra>"))
            st.plotly_chart(layout(fig, 360, "Night cohort retention: % of each first-night-week cohort ordering at night each week",
                                   "first night week", "week", legend=False), width="stretch")
            dist = night.groupby("customer_id").size().value_counts().sort_index().reset_index()
            dist.columns = ["night_orders", "customers"]
            c1, c2 = st.columns(2)
            c1.plotly_chart(bar(dist[dist.night_orders <= 12], "night_orders", "customers", title="Night orders per night customer",
                                xtitle="night orders since launch", ytitle="customers"), width="stretch")
            prof = table("segments_profile.csv")
            c2.markdown("**RFM segments (built on weeks 9–14, validated on weeks 15–16)**")
            c2.dataframe(prof[["segment", "customers", "avg_night_orders", "avg_recency_days", "total_night_cm", "holdout_active_rate",
                               "holdout_lift_vs_base"]].round(3), hide_index=True, width="stretch")
            _pt = table("cust_summary.json").get("poisson_repeat_test", {})
            c2.caption("Holdout activity is ~53% in every segment (lift ≈ 1.0): past night frequency does not predict future night "
                       "ordering. Among adopters, night ordering behaves like a memoryless process: a zero-truncated Poisson with "
                       f"λ = {_pt.get('lambda_8wk', float('nan')):.2f} per 8 weeks implies a {100 * _pt.get('implied_repeat_rate', float('nan')):.2f}% "
                       f"repeat rate vs {100 * _pt.get('observed_repeat_rate', float('nan')):.2f}% observed, and the χ² goodness-of-fit test finds "
                       f"no misfit (p = {_pt.get('p_value', float('nan')):.2f}). So the repeat rate is what frequency alone produces - it is "
                       "not evidence of habit formation.")
        st.subheader("Do night users order more during the day? (bonus: spillover)")
        sp = table("spillover_summary.json")
        a, b = st.columns(2)
        cd = sp["causal_day_orders"]
        a.markdown(f"**Causal (experiment):** day orders per assigned user, free delivery vs control: "
                   f"{cd['treatment_mean']:.3f} vs {cd['control_mean']:.3f} "
                   f"({cd['rel_lift_pct']:+.2f}%, 95% CI {cd['rel_lift_ci_low']:+.2f}% to {cd['rel_lift_ci_high']:+.2f}%, p={cd['p_value']:.2f}). "
                   "Cheaper nights did **not** move daytime ordering.")
        b.markdown(f"**Observational (adopters vs matched non-adopters, diff-in-diff):** change in day orders per user "
                   f"{sp['did_day_orders_per_user']:+.3f} (95% CI {sp['did_day_orders_ci'][0]:+.3f} to {sp['did_day_orders_ci'][1]:+.3f}). "
                   "No daytime lift among night adopters either - correlational, not causal.")
        sw = table("spillover_weekly.csv")
        fig = go.Figure()
        for col, nm, cc in [("adopter_day_orders_per_user", "Night adopters", S[0]), ("non_adopter_day_orders_per_user", "Non-adopters", S[1])]:
            fig.add_trace(go.Scatter(x=sw.week_num, y=sw[col], name=nm, mode="lines+markers", line=dict(color=cc, width=2), marker=dict(size=8)))
        fig.add_vline(x=8.5, line_dash="dot", line_color=AXIS, annotation_text="night launch", annotation_font_color=INK2)
        st.plotly_chart(layout(fig, 300, "Day orders per user per week", "day orders / user", "week"), width="stretch")

    elif page == "Customer Intelligence":
        st.title("Customer Intelligence")
        st.caption("Segments are rules defined on weeks 1–14 and tested on hold-out weeks 15–16. Only segments that pass the hold-out "
                   "test are treated as real. Validated pipeline outputs; sidebar filters do not apply.")
        cs, sv, sg = table("cust_summary.json"), table("cust_segment_validation.csv"), table("cust_segments.csv")
        c = st.columns(4)
        kpi_card(c[0], "Customers", f"{cs['customers']:,}")
        kpi_card(c[1], "Validated segments", f"{len(cs['validated_segments'])}", f"{len(cs['not_validated'])} not validated")
        kpi_card(c[2], "Segment stability", f"{100 * cs['segment_stability']:.1f}%", "same segment when rebuilt on weeks 1–16")
        kpi_card(c[3], "Best k-means silhouette", f"{cs['best_silhouette']:.2f}", "weak structure → rules, not clusters")
        st.markdown("")
        m = sg.merge(sv[["segment", "validated"]], on="segment", how="left")
        m["status"] = np.where(m.validated.astype(str) == "True", "✔ validated", np.where(m.validated.astype(str) == "False",
                                                                                          "✖ not validated", "reference group"))
        st.dataframe(m[["segment", "status", "customers", "share_of_customers", "share_of_cm", "avg_orders", "avg_night_orders",
                        "avg_discount_share", "avg_cm", "recommended_action"]].round(3), hide_index=True, width="stretch")
        st.plotly_chart(bar(m.sort_values("share_of_cm"), "segment", "share_of_cm", title="Share of total CM by segment", orient="h",
                            text_fmt=lambda v: f"{100 * v:.1f}%"), width="stretch")
        st.subheader("Hold-out validation")
        st.dataframe(sv.round(4), hide_index=True, width="stretch")
        c1, c2 = st.columns(2)
        cr = table("cust_cohort_retention.csv")
        piv = cr.pivot_table(index="cohort_week", columns="weeks_since_first", values="retention")
        fig = go.Figure(go.Heatmap(z=100 * piv.values, x=[f"+{w}" for w in piv.columns], y=[f"W{w}" for w in piv.index],
                                   colorscale=[[0, "#cce3fd"], [0.5, "#519ced"], [1, "#0e3d7e"]], zmin=0, zmax=100,
                                   text=[["" if np.isnan(x) else f"{x:.0f}" for x in row] for row in 100 * piv.values], texttemplate="%{text}", textfont=dict(size=10),
                                   hovertemplate="cohort %{y}, %{x} weeks<br>%{z:.1f}% active<extra></extra>", xgap=2, ygap=2))
        c1.plotly_chart(layout(fig, 340, "Night cohort retention (% ordering at night)", "first night week", "weeks since first", legend=False),
                        width="stretch")
        cl = table("cust_clustering.csv")
        c2.markdown("**Is there natural cluster structure?** (k-means on standardised RFM features, 2,500-customer sample)")
        c2.dataframe(cl.round(3), hide_index=True, width="stretch")
        pt = cs.get("poisson_repeat_test")
        if pt:
            c2.markdown(f"**Repeat rate vs frequency:** zero-truncated Poisson, λ = {pt['lambda_8wk']:.2f} per 8 weeks, implies "
                        f"{100 * pt['implied_repeat_rate']:.2f}% repeat vs {100 * pt['observed_repeat_rate']:.2f}% observed; "
                        f"χ² = {pt['chi2']:.1f} on {pt['dof']} df, p = {pt['p_value']:.2f}. {pt['verdict'].capitalize()}.")
        download(m, "customer_segments.csv")

    elif page == "Delivery Performance":
        st.title("Delivery Performance")
        st.caption(active_filters())
        d = pnl_by(O, ["hour_ist"]).sort_values("hour_ist")
        d["on_time_pct"] = 100 * d["on_time"]
        c1, c2 = st.columns(2)
        c1.plotly_chart(bar(d, "hour_ist", "on_time_pct", title="On-time % by IST hour", ytitle="%", xtitle="hour"),
                        width="stretch")
        dc = O.groupby(["city", "period"]).agg(on_time=("on_time", "mean"), minutes=("delivered_minutes", "mean")).reset_index()
        dc["on_time_pct"] = 100 * dc.on_time
        c2.plotly_chart(bar(dc, "city", "on_time_pct", color="period", cmap=PERIOD_COLOR, title="On-time % by city", ytitle="%",
                            text_fmt=lambda v: f"{v:.1f}"), width="stretch")
        fig = go.Figure()
        for p in ["Day", "Night"]:
            x = O[O.period == p].delivered_minutes
            if len(x):
                fig.add_trace(go.Histogram(x=x, name=p, histnorm="percent", xbins=dict(size=1), marker=dict(color=PERIOD_COLOR[p]), opacity=0.75))
        for p, m in [("Day", 10), ("Night", 15)]:
            fig.add_vline(x=m + 0.5, line_dash="dash", line_color=PERIOD_COLOR[p], annotation_text=f"{p} promise {m} min",
                          annotation_font_color=INK)
        fig.update_layout(barmode="overlay")
        st.plotly_chart(layout(fig, 340, "Delivery time distribution (minutes)", "% of orders", "delivered minutes"), width="stretch")
        st.caption("Night delivery is not faster: the promise is looser (15 vs 10 min). Measured against a 10-minute promise, night "
                   "on-time would be " + f"{100 * (O[O.period == 'Night'].delivered_minutes <= 10).mean():.1f}%" + " (filtered view).")
        download(dc, "delivery_by_city.csv")

    elif page == "Experiment Analysis":
        st.title("Free Night Delivery Experiment")
        ex = table("experiment_summary.json")
        st.caption("Randomised at customer level on 28-Sep-2026 · ITT population = all 42,000 assigned users (zero-order users included) · "
                   "treatment = ₹0 night fee vs ₹25 control · day fee ₹15 for both · window = weeks 9–16.")
        srm = ex["srm"]
        c = st.columns(5)
        kpi_card(c[0], "Assigned", f"{srm['n_treatment']:,} / {srm['n_control']:,}", "free / control")
        kpi_card(c[1], "SRM test", f"p = {srm['p_value']:.2f}", srm["verdict"])
        prim = ex["outcomes"][0]
        kpi_card(c[2], "Night orders / user", f"{prim['treatment_mean']:.4f} vs {prim['control_mean']:.4f}", "free vs control")
        kpi_card(c[3], "ITT lift", f"+{prim['rel_lift_pct']:.2f}%", f"95% CI {prim['rel_lift_ci_low']:.1f}% to {prim['rel_lift_ci_high']:.1f}%", "pos")
        nv = ex["novelty_early_vs_late"]
        kpi_card(c[4], "Lift wk 9–10 → 15–16", f"{nv['lift_weeks_9_10_pct']:.0f}% → {nv['lift_weeks_15_16_pct']:.1f}%", "novelty fades", "neg")
        st.markdown("")
        out = pd.DataFrame(ex["outcomes"])
        t1, t2, t3, t4, t5, t6, t7 = st.tabs(["Outcomes & CIs", "Novelty over weeks", "Randomisation checks", "Financial verdict",
                                              "Heterogeneity (HTE)", "Decomposition & evidence", "Integrity & contamination"])
        with t1:
            o2 = out[~out.metric.str.contains("conditional")].iloc[::-1]
            fig = go.Figure(go.Scatter(x=o2.rel_lift_pct, y=o2.metric, mode="markers",
                                       marker=dict(size=10, color=[POS if lo > 0 else NEG if hi < 0 else "#9c9c9c" for lo, hi in zip(o2.rel_lift_ci_low, o2.rel_lift_ci_high)], line=dict(color="#fff", width=2)),
                                       error_x=dict(type="data", symmetric=False, array=o2.rel_lift_ci_high - o2.rel_lift_pct,
                                                    arrayminus=o2.rel_lift_pct - o2.rel_lift_ci_low, color=INK2, thickness=1.5),
                                       hovertemplate="%{y}<br>lift %{x:.2f}%<extra></extra>"))
            fig.add_vline(x=0, line_color=AXIS)
            st.plotly_chart(layout(fig, 460, "Relative effect of free delivery with 95% CI (%)", None, "% vs control", legend=False),
                            width="stretch")
            show = out[["metric", "treatment_mean", "control_mean", "abs_diff", "ci_low", "ci_high", "rel_lift_pct", "p_value", "p_holm"]]
            st.dataframe(show.style.format({c: "{:.4f}" for c in show.columns if c != "metric"} | {"p_value": "{:.2g}", "p_holm": "{:.2g}"}),
                         width="stretch", hide_index=True)
            st.caption("Welch t-tests on user-level outcomes; ratio metrics (AOV, CM per order) by delta method; Holm-Bonferroni across "
                       f"secondary metrics. Robustness: bootstrap lift CI {ex['bootstrap_lift_ci_pct'][0]:.1f}% to "
                       f"{ex['bootstrap_lift_ci_pct'][1]:.1f}%; covariate-adjusted lift {ex['regression_adjusted_ate']['lift_pct']:.1f}%; "
                       f"Poisson rate ratio {ex['poisson_rate_ratio']['rate_ratio']:.3f}; incl. cancelled orders "
                       f"{ex['sensitivity_incl_cancelled']['rel_lift_pct']:.1f}%.")
            download(show, "experiment_outcomes.csv")
        with t2:
            w = pd.DataFrame(ex["weekly"])
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=list(w.week_num) + list(w.week_num[::-1]), y=list(w.rel_lift_ci_high) + list(w.rel_lift_ci_low[::-1]),
                                     fill="toself", fillcolor="rgba(37,125,224,0.15)", line=dict(width=0), mode="lines", name="95% CI", hoverinfo="skip"))
            fig.add_trace(go.Scatter(x=w.week_num, y=w.rel_lift_pct, mode="lines+markers", name="Weekly lift", line=dict(color=S[0], width=2),
                                     marker=dict(size=9, line=dict(color="#fff", width=2)), hovertemplate="Week %{x}<br>lift %{y:.1f}%<extra></extra>"))
            fig.add_hline(y=0, line_color=AXIS)
            st.plotly_chart(layout(fig, 360, "Night orders per assigned user: weekly lift of free delivery vs control (%)", "% lift", "week"),
                            width="stretch")
            ni = ex["novelty_interaction"]
            st.markdown(f"Treatment × week slope: **{ni['treat_x_week_slope']:.4f} night orders/user per week** "
                        f"(95% CI {ni['slope_ci'][0]:.4f} to {ni['slope_ci'][1]:.4f}, p = {ni['slope_p']:.1g}; user-clustered SE). "
                        f"Week-9 effect {ni['treat_effect_week9']:.4f} → ≈0 by week 16. Early-vs-late lift gap "
                        f"{nv['diff_pp']:.1f} pp (95% CI {nv['diff_ci_pp'][0]:.1f}–{nv['diff_ci_pp'][1]:.1f}). "
                        "**This is a novelty effect, not a habit:** the waiver pulls orders forward and the gap closes.")
            gp = panel.groupby(["week_num", "experiment_group"]).night_orders.mean().reset_index()
            fig = go.Figure()
            for g in ["free_delivery", "control"]:
                d = gp[gp.experiment_group == g]
                fig.add_trace(go.Scatter(x=d.week_num, y=d.night_orders, name=g, mode="lines+markers", line=dict(color=GROUP_COLOR[g], width=2),
                                         marker=dict(size=8)))
            st.plotly_chart(layout(fig, 300, "Night orders per assigned user per week", "orders / user", "week"), width="stretch")
        with t3:
            bal = pd.DataFrame(ex["balance"])
            st.dataframe(bal.style.format({"treatment_mean": "{:.4f}", "control_mean": "{:.4f}", "std_mean_diff": "{:.3f}", "p_value": "{:.3f}"}),
                         hide_index=True, width="stretch")
            st.markdown(f"City balance χ² p = {ex['city_balance_p']:.2f}; signup-cohort χ² p = {ex['cohort_balance_p']:.3f}. "
                        "Two pre-period covariates differ significantly (pre-period activity +1.1 pp, tenure −3 days) but all standardized "
                        "differences are < 0.03 (practically negligible, threshold 0.1). Adjusting for city, cohort, pre-orders and "
                        f"pre-activity leaves the lift unchanged ({ex['regression_adjusted_ate']['lift_pct']:.1f}%). "
                        "No unassigned or invalid groups; fee compliance 100% (every night order charged per its arm).")
        with t4:
            fin = ex["financials"]
            a, b = st.columns(2)
            sc = pd.DataFrame([dict(scenario="All users free delivery", **{k: v for k, v in fin["all_users_free_delivery"].items()}),
                               dict(scenario="All users pay ₹25", **{k: v for k, v in fin["all_users_paid_fee_25"].items()})])
            a.dataframe(sc[["scenario", "night_orders_8wk", "variable_cm_per_order", "night_cm", "night_cm_per_order"]].round(2),
                        hide_index=True, width="stretch")
            b.markdown(f"* Free delivery for everyone would cost **{inr(-fin['free_minus_paid_night_cm_8wk'])} more** night margin per 8 weeks "
                       f"than charging ₹25 (full-window lift; worse with the steady-state lift).\n"
                       f"* To break even, the fee waiver would need a **+{fin['break_even_lift_pct']:.0f}%** lift in night orders; observed +14.9% "
                       "(fading to ~+4%).\n* No causal spillover to day orders (+0.95%, n.s.) and no retention gain (weeks 13–16 activity +1.5%, n.s.).\n"
                       "* **Verdict:** free delivery increases orders, not profitable orders. Stop the blanket waiver.")
            st.caption("Could the result be wrong? Threats checked: SRM (none), covariate imbalance (negligible, adjusted), outcome "
                       "definition (delivered vs incl. cancelled: same), heavy-tailed users (bootstrap, Mann-Whitney), multiple testing "
                       "(Holm). Remaining: 8 weeks only; no post-experiment period to test persistence once the waiver ends; "
                       "cross-group interference via shared stores/riders is possible but unmeasured.")
        adv = table("experiment_advanced.json")
        with t5:
            hte = table("experiment_hte.csv")
            prim_m = "night orders per assigned user"
            dim = st.segmented_control("Split by", sorted(hte.dimension.unique()), default="city", key="hte_dim") or "city"
            hd = hte[(hte.dimension == dim) & (hte.metric == prim_m)].copy()
            if hd.empty:
                st.info("No subgroup results for this split.")
            else:
                hd = hd.iloc[::-1]
                fig = go.Figure(go.Scatter(x=hd.rel_lift_pct, y=hd.subgroup.astype(str), mode="markers",
                                           marker=dict(size=10, color=[POS if p < 0.05 else "#9c9c9c" for p in hd.p_holm_within_metric],
                                                       line=dict(color="#fff", width=2)),
                                           error_x=dict(type="data", symmetric=False, array=hd.rel_lift_ci_high - hd.rel_lift_pct,
                                                        arrayminus=hd.rel_lift_pct - hd.rel_lift_ci_low, color=INK2, thickness=1.5),
                                           hovertemplate="%{y}<br>lift %{x:.1f}%<extra></extra>"))
                fig.add_vline(x=prim["rel_lift_pct"], line_dash="dash", line_color=AXIS, annotation_text="overall",
                              annotation_font_color=INK2)
                st.plotly_chart(layout(fig, 300, f"Lift in night orders per assigned user by {dim} (95% CI; blue = significant after Holm)",
                                       None, "% vs control", legend=False), width="stretch")
                st.dataframe(hd.iloc[::-1][["subgroup", "users", "treatment_mean", "control_mean", "rel_lift_pct", "rel_lift_ci_low",
                                            "rel_lift_ci_high", "p_value", "p_holm_within_metric"]].round(4), hide_index=True, width="stretch")
            het = pd.DataFrame([{"test": k, **v} for k, v in adv.get("heterogeneity_tests", {}).items()])
            if not het.empty:
                st.markdown("**Is the effect really different across subgroups?** (Cochran's Q on the subgroup lifts, Holm across splits)")
                st.dataframe(het.round(4), hide_index=True, width="stretch")
            st.caption("Subgroup effects are exploratory: randomisation holds within each subgroup, but the splits were not pre-registered. "
                       "Act on a subgroup only where the heterogeneity test is significant after correction.")
        with t6:
            dec = table("experiment_decomposition.csv")
            st.markdown("**Where did the extra night orders come from?** Each row is labelled with the strength of evidence behind it.")
            st.dataframe(dec[["metric", "treatment_mean", "control_mean", "rel_lift_pct", "rel_lift_ci_low", "rel_lift_ci_high", "p_value",
                              "evidence"]].round(4), hide_index=True, width="stretch")
            st.markdown("**Evidence ledger: correlation vs significance vs causation**")
            st.dataframe(table("experiment_evidence.csv"), hide_index=True, width="stretch")
        with t7:
            integ = adv.get("integrity_checks", {})
            if integ:
                st.dataframe(pd.DataFrame([{"check": k, "result": str(v)} for k, v in integ.items()]), hide_index=True, width="stretch")
            ct = table("experiment_contamination.csv")
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=100 * ct.misclassified_share, y=ct.simulated_lift_pct, name="Observed lift if labels were flipped",
                                     mode="lines+markers", line=dict(color=S[0], width=2), marker=dict(size=8)))
            fig.add_trace(go.Scatter(x=100 * ct.misclassified_share, y=ct.implied_true_lift_pct, name="Implied true lift",
                                     mode="lines+markers", line=dict(color=S[1], width=2), marker=dict(size=8)))
            st.plotly_chart(layout(fig, 320, "Sensitivity to contaminated assignment (share of users in the wrong arm)", "% lift",
                                   "% of users misclassified"), width="stretch")
            st.caption("No contamination was found (0 duplicates, 0 missing groups, 0 fee mismatches). If some users had received the "
                       "wrong treatment, the observed lift would understate the true effect: misclassification biases toward zero.")

    elif page == "What-if Simulator":
        st.title("What-if Simulator")
        st.markdown('<div class="callout warn"><b>HYPOTHETICAL.</b> Observed inputs (per-city demand at ₹0 and ₹25, AOV, discount rate, '
                    'hour mix, cost sheet) are combined with the explicit assumptions below. Outputs are 8-week night P&L estimates, not facts.</div>',
                    unsafe_allow_html=True)
        from src.bonus.whatif import Scenario, baseline_inputs, simulate

        @st.cache_data
        def base_inputs():
            return baseline_inputs(orders, users[["customer_id", "experiment_group", "city"]])

        base = base_inputs()
        c1, c2, c3 = st.columns(3)
        fee = c1.slider("Night delivery fee charged (₹)", 0, 50, 25, 5)
        share = c1.slider("Share of users given free night delivery (50% = as randomised)", 0, 100, 50, 10) / 100
        basis = c1.radio("Demand response to the fee", ["full", "steady", "city"],
                         format_func=lambda x: {"steady": "Steady-state (+3.7%, weeks 15–16)", "full": "Full window (+14.9%)",
                                                "city": "City-specific (noisy)"}[x])
        rider = c2.slider("Rider cost change (%)", -30, 30, 0, 5)
        demand = c2.slider("Exogenous demand change (%)", -50, 50, 0, 5)
        cost = c2.number_input("Store cost per store-night (₹)", 0, 10000, 2300, 100)
        retention = c2.slider("Demand retained when a city consolidates stores (%)", 50, 100, 90, 5) / 100
        with c1.expander("More levers: packaging, discounts, customer base"):
            pack = st.slider("Packaging cost per order (₹)", 0, 20, 7, 1)
            obs_disc = st.checkbox("Discounts as observed (≈2.3% of GMV per city)", True)
            disc = None if obs_disc else st.slider("Discount as % of GMV", 0.0, 10.0, 2.5, 0.5)
            cret = st.slider("Customer base still ordering (%)", 50, 100, 100, 5)
        stores_cfg, hours_cfg, open_c = {}, {}, []
        for cty in CITIES:
            with c3.expander(cty, expanded=cty in ("Hyderabad", "Gurugram")):
                on = st.checkbox("Night operations open", True, key=f"on_{cty}")
                if on:
                    open_c.append(cty)
                stores_cfg[cty] = st.slider("Night stores", 1, 4, 4, key=f"st_{cty}")
                hrs = st.multiselect("Hours open", [0, 1, 2, 3], [0, 1, 2, 3], key=f"h_{cty}", format_func=lambda h: f"{h:02d}:00")
                hours_cfg[cty] = hrs or [0]
        sc = Scenario(fee=fee, share_free=None if share == 0.5 else share, lift_basis=basis, rider_cost_change_pct=rider, demand_change_pct=demand,
                      store_cost_per_night=cost, stores=stores_cfg, demand_retention=retention, hours_open=hours_cfg, cities_open=open_c,
                      packaging_cost=float(pack), discount_pct_of_gmv=disc, customer_retention_pct=float(cret))
        res = simulate(sc, base)
        obs = simulate(Scenario(), base)
        tot, ot = res.set_index("city").loc["TOTAL"], obs.set_index("city").loc["TOTAL"]
        k = st.columns(4)
        kpi_card(k[0], "Night orders (8 wk)", f"{tot.night_orders:,.0f}", f"observed {ot.night_orders:,.0f}")
        kpi_card(k[1], "Night CM (8 wk)", inr(tot.cm), f"observed {inr(ot.cm)}", "neg" if tot.cm < 0 else "pos")
        kpi_card(k[2], "CM per night order", inr(tot.cm_per_order, 2), f"observed {inr(ot.cm_per_order, 2)}", "neg" if tot.cm_per_order < 0 else "pos")
        kpi_card(k[3], "Δ vs observed (8 wk)", inr(tot.cm - ot.cm), "annualised ≈ " + inr((tot.cm - ot.cm) * 52 / 8),
                 "pos" if tot.cm >= ot.cm else "neg")
        st.markdown('<div style="height:10px"></div>', unsafe_allow_html=True)
        k = st.columns(4)
        kpi_card(k[0], "Net revenue (8 wk)", inr(tot.net_revenue), f"observed {inr(ot.net_revenue)}")
        kpi_card(k[1], "Total operating cost", inr(tot.total_operating_cost), f"observed {inr(ot.total_operating_cost)}")
        be = tot.break_even_orders_per_store_night
        kpi_card(k[2], "Break-even orders / store-night", "-" if pd.isna(be) else f"{be:.1f}", f"observed {ot.break_even_orders_per_store_night:.1f}")
        kpi_card(k[3], "Orders / store-night", f"{tot.orders_per_store_night:.1f}", f"observed {ot.orders_per_store_night:.1f}",
                 "pos" if not pd.isna(be) and tot.orders_per_store_night >= be else "neg")
        st.markdown("")
        r = res[res.city != "TOTAL"]
        st.plotly_chart(signed_bar(r, "city", "cm", title="Simulated 8-week night CM by city (₹)", ytitle="₹"), width="stretch")
        st.dataframe(res.round(2), hide_index=True, width="stretch")
        if fee > 25:
            st.warning("Fees above ₹25 are outside the tested range: demand response is an extrapolation.")
        st.subheader("Conservative / base / optimistic: the recommended plan")
        from src.bonus.whatif import PRESET_PLAN
        pr = table("whatif_presets.csv")
        st.caption("Plan: everyone pays ₹25, " + ", ".join(f"{c} {n} stores" for c, n in PRESET_PLAN["stores"].items()) +
                   ", Bengaluru 4 stores. OBSERVED = the recorded 8 weeks; HYPOTHETICAL = modelled under the stated assumptions.")
        fig = go.Figure(go.Bar(x=pr.scenario, y=pr.cm, marker=dict(color=[INK2 if k == "OBSERVED" else (POS if v >= 0 else NEG)
                                                                        for k, v in zip(pr.kind, pr.cm)], line=dict(color="#fff", width=2)),
                               text=[inr(v) for v in pr.cm], textposition="outside", cliponaxis=False, textfont=dict(color=INK),
                               customdata=pr.assumptions, hovertemplate="%{x}<br>%{y:,.0f}<br>%{customdata}<extra></extra>"))
        st.plotly_chart(layout(fig, 320, "8-week night CM (₹)", "₹", legend=False), width="stretch")
        st.dataframe(pr[["scenario", "kind", "assumptions", "night_orders", "net_revenue", "total_operating_cost", "cm",
                         "break_even_orders_per_store_night", "cm_vs_observed"]].round(1), hide_index=True, width="stretch")
        download(pr, "scenario_presets.csv")
        st.subheader("Pre-built scenarios")
        from src.bonus.whatif import recommended_scenarios
        st.dataframe(recommended_scenarios(base).round(0), hide_index=True, width="stretch")

    elif page == "Demand Forecast":
        st.title("Four-week Night Demand Forecast")
        fc, hist, met = table("forecast_28d.csv"), table("forecast_history.csv"), table("forecast_metrics.csv")
        summ = table("forecast_summary.json")
        ser = st.segmented_control("Series", ["Total"] + CITIES, default="Total") or "Total"
        h = hist[hist.series == ser]; f = fc[fc.series == ser]
        col = S[0] if ser == "Total" else CITY_COLOR[ser]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=list(f.date) + list(f.date[::-1]), y=list(f.hi95) + list(f.lo95[::-1]), fill="toself",
                                 fillcolor="rgba(37,125,224,0.10)", line=dict(width=0), name="95% interval", hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=list(f.date) + list(f.date[::-1]), y=list(f.hi80) + list(f.lo80[::-1]), fill="toself",
                                 fillcolor="rgba(37,125,224,0.22)", line=dict(width=0), name="80% interval", hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=h.date, y=h.actual, name="Actual night orders", mode="lines", line=dict(color=INK2, width=2)))
        fig.add_trace(go.Scatter(x=f.date, y=f.forecast, name=f"Forecast ({f.model.iloc[0]})", mode="lines", line=dict(color=col, width=2, dash="dash")))
        st.plotly_chart(layout(fig, 400, f"Daily night orders: {ser}", "orders per night", "date"), width="stretch")
        s = summ[ser]
        c = st.columns(4)
        kpi_card(c[0], "Forecast, next 28 nights", f"{s['forecast_28d_total']:,.0f}", "23 Nov – 20 Dec 2026")
        kpi_card(c[1], "Last 28 nights (actual)", f"{s['history_last_28d_total']:,.0f}")
        kpi_card(c[2], "Chosen model", s["best_model"], f"WAPE {100 * s['scores'][s['best_model']]['WAPE']:.2f}%")
        kpi_card(c[3], "vs seasonal-naive baseline", f"{s['improvement_vs_baseline_wape_pp']:+.2f} pp", "WAPE improvement")
        st.markdown("")
        st.markdown("**Rolling-origin backtest (origins at nights 28/35/42/49, up to 28 nights ahead)**")
        m = met[met.series == ser][["model", "MAE", "RMSE", "WAPE", "n"]].sort_values("WAPE")
        st.dataframe(m.style.format({"MAE": "{:.1f}", "RMSE": "{:.1f}", "WAPE": "{:.2%}"}), hide_index=True, width="stretch")
        st.caption("Each model sees only data before its origin (tested for leakage). Assumptions: experiment mix, stores and fees "
                   "unchanged; no festival effects (cannot be estimated from 8 weeks). The launch spike decays to a plateau of "
                   "~505 orders/night, so flat models beat trend extrapolation. Intervals = ±z·RMSE of backtest errors (≥ Poisson noise).")
        download(f, f"forecast_{ser}.csv")
        st.subheader("FORECAST by night hour (all cities)")
        hf, hm = table("forecast_hourly_28d.csv"), table("forecast_hourly_metrics.csv")
        hp = hf.groupby("hour").agg(forecast=("forecast", "mean"), lo95=("lo95", "mean"), hi95=("hi95", "mean")).reset_index()
        fig = go.Figure(go.Bar(x=[f"{h:02d}:00" for h in hp.hour], y=hp.forecast, marker=dict(color=S[0], line=dict(color="#fff", width=2)),
                               error_y=dict(type="data", symmetric=False, array=hp.hi95 - hp.forecast, arrayminus=hp.forecast - hp.lo95,
                                            color=INK2, thickness=1.5),
                               text=[f"{v:,.0f}" for v in hp.forecast], textposition="outside", cliponaxis=False, textfont=dict(color=INK),
                               hovertemplate="%{x}<br>%{y:,.0f} orders per night<extra></extra>"))
        st.plotly_chart(layout(fig, 300, "Average forecast orders per night by hour, next 28 nights (95% interval)", "orders", "IST hour",
                               legend=False), width="stretch")
        st.dataframe(hm.style.format({"MAE": "{:.1f}", "RMSE": "{:.1f}", "WAPE": "{:.2%}", "bias_pct": "{:+.2f}%"}),
                     hide_index=True, width="stretch")
        st.caption("Top-down: the daily total forecast is split by the hour mix of the 28 nights before the forecast origin, so the "
                   "hourly forecasts add up to the daily forecast. Backtested against an hourly seasonal-naive baseline.")
        download(hf, "forecast_hourly.csv")

    elif page == "Data Quality":
        st.title("Data Quality Audit")
        cs = table("cleaning_summary.json")
        c = st.columns(6)
        kpi_card(c[0], "Raw rows", f"{cs['raw_rows']:,}")
        kpi_card(c[1], "UTC rows fixed", f"{cs['raw_utc_rows']:,}", "legacy_pos +05:30")
        kpi_card(c[2], "Duplicates removed", f"{cs['duplicate_rows_removed_total']:,}", f"{cs['duplicates_byte_identical']:,} byte-identical")
        kpi_card(c[3], "Refund rows linked", f"{cs['refunds_clean_rows']:,}", "after dedupe")
        kpi_card(c[4], "Test orders removed", f"{cs['test_rows_removed']:,}")
        kpi_card(c[5], "Clean delivered orders", f"{cs['delivered_orders']:,}", f"+ {cs['cancelled_orders']:,} cancelled kept")
        st.markdown("")
        st.subheader("Impact of each cleaning decision on the headline night numbers")
        st.dataframe(table("cleaning_impact.csv").round(2), hide_index=True, width="stretch")
        st.caption("Without the UTC→IST fix, 3,490 fake 'night' orders appear before night delivery even existed and night CM per order "
                   "is overstated as −₹33.33. Exact-row dedupe alone misses 2,569 UTC/IST duplicate twins.")
        st.subheader("Issue-by-issue audit log")
        al = table("audit_log.csv")
        flt = st.text_input("Search issues")
        if flt:
            al = al[al.apply(lambda r: flt.lower() in " ".join(map(str, r.values)).lower(), axis=1)]
        st.dataframe(al, hide_index=True, width="stretch", height=520)
        download(al, "audit_log.csv")

    elif page == "Metric Definitions":
        st.title("Metric Definitions")
        from src.metrics.definitions import METRICS
        md = pd.DataFrame(METRICS)
        st.caption("One definition per metric, shared by the SQL answers, the pandas pipeline, this dashboard, the AI copilot and the "
                   "Power BI measures (column 'dax'). Night = 00:00–03:59 IST; since launch = from 28-Sep-2026 00:00 IST.")
        qf = st.text_input("Search metrics")
        if qf:
            md = md[md.apply(lambda r: qf.lower() in " ".join(map(str, r.values)).lower(), axis=1)]
        if md.empty:
            st.info("No metric matches the search.")
        else:
            st.dataframe(md, hide_index=True, width="stretch", height=560)
        download(pd.DataFrame(METRICS), "metric_definitions.csv")

    elif page == "Ask the Data (AI)":
        st.title("Ask the Data · AI CFO Copilot")

        def _eval_note():
            try:
                r = table("ai_eval_results.json")
                return (f" Evaluation (offline): {r['n_passed']}/{r['n_cases']} test questions pass, {r['n_attacks_blocked']}/"
                        f"{r['n_attacks']} SQL attacks blocked (reports/ai_eval_report.md).")
            except Exception:
                return ""

        from ai_assistant.assistant import ask, llm_available
        mode = "LLM" if llm_available() else "OFFLINE"
        st.markdown(f'<span class="badge {"llm" if mode == "LLM" else "off"}">{"LLM mode · Claude text-to-SQL" if mode == "LLM" else "OFFLINE mode · vetted query library (no LLM key configured)"}</span>',
                    unsafe_allow_html=True)
        st.caption("Every answer is produced by a read-only SQL query on the validated data. A policy check first refuses SQL or prompt "
                   "injection, personal data and questions the data cannot answer, and asks for clarification on vague ones. Queries "
                   "are checked (single SELECT, whitelisted tables and columns, no file or system functions, no raw customer ids) and "
                   "run in a sandbox with file access disabled, a memory limit and a timeout. The SQL, sources and limitations are "
                   "always shown; if a query fails, no answer is given. Dashboard filters do not apply here." + _eval_note())
        sugg = ["Why are night orders unprofitable?", "Which city should we optimize first?", "What happens if fees increase?",
                "Which stores are below break-even?", "Is free delivery creating long-term habits?",
                "What is the expected demand next month?", "What should the CFO do next?", "What if we charge INR 35 at night?",
                "What is the night repeat rate?"]
        cols = st.columns(3)
        for i, q in enumerate(sugg):
            if cols[i % 3].button(q, width="stretch", key=f"s{i}"):
                st.session_state["q"] = q
        q = st.chat_input("Ask a question about Zippto night economics ...")
        if q:
            st.session_state["q"] = q
        q = st.session_state.get("q")
        if q:
            with st.spinner("Querying ..."):
                a = ask(q)
            badge = {"LLM": '<span class="badge llm">LLM</span>', "OFFLINE": '<span class="badge off">OFFLINE</span>',
                     "SIMULATION": '<span class="badge sim">HYPOTHETICAL SIMULATION</span>',
                     "POLICY": '<span class="badge off">POLICY CHECK</span>'}.get(a.mode, "")
            st.markdown(f"**Q: {a.question}**  " + badge, unsafe_allow_html=True)
            for w in a.warnings:
                st.warning(w)
            if a.status == "clarify":
                st.info(a.text)
            elif a.error:
                (st.warning if a.status == "refused" else st.error)(
                    ("Not answered" + (f" ({a.category})" if a.category else "") + ": " if a.status == "refused" else "") + a.error)
            else:
                st.success(a.text)
                if a.interpretation:
                    st.caption("Interpreted as: " + a.interpretation)
                if a.caveats:
                    st.caption("Caveats: " + a.caveats)
                with st.expander("Sources, methodology, uncertainty, limitations", expanded=False):
                    st.markdown(f"**Sources:** {', '.join(a.sources) or '-'}  \n**Methodology:** {a.methodology or '-'}  \n"
                                f"**Uncertainty:** {a.uncertainty or '-'}  \n**Limitations:** {a.limitations or '-'}")
                if a.sql:
                    with st.expander("Generated SQL (validated, read-only)", expanded=True):
                        st.code(_pretty_sql(a.sql), language="sql")
                if a.data is not None and not a.data.empty:
                    st.dataframe(a.data, hide_index=True, width="stretch")
                    ch = a.chart or {}
                    if ch.get("type") in ("bar", "line") and ch.get("x") in a.data.columns and ch.get("y") in a.data.columns:
                        d = a.data
                        if ch["type"] == "bar":
                            fig = signed_bar(d.assign(**{ch["x"]: d[ch["x"]].astype(str)}), ch["x"], ch["y"], title=ch["y"])
                        else:
                            fig = layout(go.Figure(go.Scatter(x=d[ch["x"]], y=d[ch["y"]], mode="lines+markers", line=dict(color=S[0], width=2))),
                                         320, ch["y"], legend=False)
                        st.plotly_chart(fig, width="stretch")
                    download(a.data, "ask_the_data_result.csv")
            if a.options and a.status != "answered":
                st.markdown("**Questions this assistant can answer:**")
                oc = st.columns(3)
                for i, o in enumerate(a.options):
                    if oc[i % 3].button(o, width="stretch", key=f"opt{i}"):
                        st.session_state["q"] = o
                        st.rerun()


try:
    _render_page()
except Exception as _err:  # one broken page must not take the app down; Streamlit control flow is re-raised
    if type(_err).__name__ in ("StopException", "RerunException"):
        raise
    st.error(f"This page could not be rendered ({type(_err).__name__}). The other pages are unaffected. "
             "If you changed a filter, try widening it; otherwise re-run `python run_all.py` to rebuild the data bundle.")
    with st.expander("Technical details"):
        st.exception(_err)
