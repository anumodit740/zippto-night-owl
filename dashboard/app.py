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
    labels = [f"{v:,.2f}" for v in df[y]] if len(df) <= 12 else None
    fig = go.Figure(go.Bar(**kw, marker=dict(color=cols, line=dict(color="#ffffff", width=2)),
                           text=labels, textposition="outside", cliponaxis=False, textfont=dict(color=INK),
                           hovertemplate="%{x}<br>%{y:,.2f}<extra></extra>" if orient == "v" else "%{y}<br>%{x:,.2f}<extra></extra>"))
    return layout(fig, h, title, ytitle, legend=False)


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
PAGES = ["Executive Overview", "Night vs Day", "City Profitability", "Hourly Unit Economics",
         "Customer Behaviour & Retention", "Delivery Performance", "Experiment Analysis", "What-if Simulator",
         "Demand Forecast", "Data Quality", "Ask the Data (AI)"]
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

d_from, d_to = (dr if isinstance(dr, (list, tuple)) and len(dr) == 2 else (dmin, dmax))
F = Filters(cities=f_city or None, date_from=pd.Timestamp(d_from), date_to=pd.Timestamp(d_to), weeks=f_week or None,
            hour_bands=f_band or None, periods=f_period or None, groups=f_group or None, stores=f_store or None,
            cohorts=f_cohort or None, post_launch_only=since)
O = apply_filters(orders, F)
if O.empty and page not in ("Experiment Analysis", "What-if Simulator", "Demand Forecast", "Data Quality", "Ask the Data (AI)"):
    st.warning("No orders match the current filters.")
    st.stop()


def active_filters():
    parts = [f"{k}: {', '.join(map(str, v))}" for k, v in
             [("City", f_city), ("Week", f_week), ("Band", f_band), ("Period", f_period), ("Group", f_group),
              ("Store", f_store), ("Cohort", f_cohort)] if v]
    parts.append("since launch" if since else "all 16 weeks")
    return " · ".join(parts)


# ============================================================================= pages
if page == "Executive Overview":
    st.title("Executive Overview")
    st.caption(f"Cleaned delivered orders · {active_filters()}")
    k = kpis(O, store_nights, F)
    kpi_row(k)
    st.markdown("")
    st.markdown('<div class="callout warn"><b>Decision:</b> Night delivery loses money today: '
                '<b>−₹21.52 per night order</b> (−₹6.3 L over 8 weeks) vs <b>+₹97.17 per day order</b>. '
                'Keep nights in Bengaluru and Mumbai <b>with the ₹25 fee</b>, end the blanket free-delivery waiver, '
                'and consolidate Hyderabad & Gurugram night stores (they run at half the 47-orders break-even). '
                '<span class="small">(Figures shown for the unfiltered since-launch view.)</span></div>', unsafe_allow_html=True)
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
    c.info("**City volume decides it.** With the ₹25 fee, Bengaluru (+₹10.58) and Mumbai (+₹4.31) night orders are already "
           "profitable; Hyderabad and Gurugram lose ~₹38/order even when paid (≈23 orders per store-night).")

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
    st.plotly_chart(layout(fig, 300, None, None, "IST hour", legend=False), width="stretch")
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
                                   text=np.round(100 * ret.values, 0), texttemplate="%{text}", textfont=dict(size=10),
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
        c2.caption("Holdout activity is ~53% in every segment (lift ≈ 1.0): past night frequency does not predict future night "
                   "ordering. Among adopters, night ordering behaves like a memoryless process (a zero-truncated Poisson with "
                   "λ≈3.1 per 8 weeks fits the count distribution), so the 85.7% repeat rate is what frequency alone produces - "
                   "it is not evidence of habit formation.")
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
    t1, t2, t3, t4 = st.tabs(["Outcomes & CIs", "Novelty over weeks", "Randomisation checks", "Financial verdict"])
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
                                 fill="toself", fillcolor="rgba(37,125,224,0.15)", line=dict(width=0), name="95% CI", hoverinfo="skip"))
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
                  store_cost_per_night=cost, stores=stores_cfg, demand_retention=retention, hours_open=hours_cfg, cities_open=open_c)
    res = simulate(sc, base)
    obs = simulate(Scenario(), base)
    tot, ot = res.set_index("city").loc["TOTAL"], obs.set_index("city").loc["TOTAL"]
    k = st.columns(4)
    kpi_card(k[0], "Night orders (8 wk)", f"{tot.night_orders:,.0f}", f"observed {ot.night_orders:,.0f}")
    kpi_card(k[1], "Night CM (8 wk)", inr(tot.cm), f"observed {inr(ot.cm)}", "neg" if tot.cm < 0 else "pos")
    kpi_card(k[2], "CM per night order", inr(tot.cm_per_order, 2), f"observed {inr(ot.cm_per_order, 2)}", "neg" if tot.cm_per_order < 0 else "pos")
    kpi_card(k[3], "Δ vs observed (8 wk)", inr(tot.cm - ot.cm), "annualised ≈ " + inr((tot.cm - ot.cm) * 52 / 8),
             "pos" if tot.cm >= ot.cm else "neg")
    st.markdown("")
    r = res[res.city != "TOTAL"]
    st.plotly_chart(signed_bar(r, "city", "cm", title="Simulated 8-week night CM by city (₹)", ytitle="₹"), width="stretch")
    st.dataframe(res.round(2), hide_index=True, width="stretch")
    if fee > 25:
        st.warning("Fees above ₹25 are outside the tested range: demand response is an extrapolation.")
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

elif page == "Ask the Data (AI)":
    st.title("Ask the Data")
    from ai_assistant.assistant import ask, llm_available
    mode = "LLM" if llm_available() else "OFFLINE"
    st.markdown(f'<span class="badge {"llm" if mode == "LLM" else "off"}">{"LLM mode · Claude text-to-SQL" if mode == "LLM" else "OFFLINE mode · vetted query library (no LLM key configured)"}</span>',
                unsafe_allow_html=True)
    st.caption("Every answer is produced by a read-only SQL query on the validated data. Queries are checked (single SELECT, "
               "whitelisted tables, no file or system functions) and run in a sandbox with file access disabled. The SQL and the "
               "raw result are always shown. If a query fails, no answer is given. Dashboard filters do not apply here.")
    sugg = ["Which city loses the most money at night?", "Which hour is most profitable?", "Does free delivery improve night orders?",
            "What is the night repeat rate?", "Which city should reduce night operations?", "What happens if the delivery fee changes to 30?"]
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
        st.markdown(f"**Q: {a.question}**  " + {"LLM": '<span class="badge llm">LLM</span>', "OFFLINE": '<span class="badge off">OFFLINE</span>',
                                                  "SIMULATION": '<span class="badge sim">HYPOTHETICAL SIMULATION</span>'}[a.mode],
                    unsafe_allow_html=True)
        for w in a.warnings:
            st.warning(w)
        if a.error:
            st.error(a.error)
        else:
            st.success(a.text)
            if a.caveats:
                st.caption("Caveats: " + a.caveats)
            if a.sql:
                with st.expander("Generated SQL (validated, read-only)", expanded=True):
                    st.code(a.sql, language="sql")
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
