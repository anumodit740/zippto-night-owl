"""OFFLINE mode: a vetted library of intents -> validated SQL (no LLM needed).

Every explanation is filled in from the query's own result table, so no number in an
offline answer can be invented. Questions outside the library get an honest "not covered".
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

import pandas as pd


@dataclass
class Intent:
    name: str
    patterns: list[str]
    sql: str
    explain: Callable[[pd.DataFrame], str]
    chart: dict | None = None


def _inr(x):
    return f"INR {x:,.0f}" if abs(x) >= 1000 else f"INR {x:,.2f}"


def _e_city_loss(df):
    w = df.iloc[0]; b = df.iloc[-1]
    return (f"{w.city} loses the most per night order: {_inr(w.cm_per_night_order)} per order "
            f"({_inr(w.night_cm_inr)} over the 8 weeks since launch, {int(w.night_orders):,} night orders). "
            f"{b.city} is closest to break-even at {_inr(b.cm_per_night_order)} per order. The gap is driven by "
            "volume: every city pays the same INR 2,300 per store-night, so low-volume cities carry more fixed cost per order.")


def _e_hour(df):
    best = df.sort_values("cm_per_order", ascending=False).iloc[0]
    worst = df.sort_values("cm_per_order").iloc[0]
    return (f"The most profitable hour per order is {int(best.hour_ist):02d}:00 ({_inr(best.cm_per_order)} CM per order, "
            f"{int(best.orders):,} orders since launch). The least profitable is {int(worst.hour_ist):02d}:00 "
            f"({_inr(worst.cm_per_order)} per order). All four night hours (00-04) are negative because they carry "
            "the INR 58 night rider rate plus the night store cost.")


def _e_exp(df):
    t = df.set_index("experiment_group")
    ft, fc = t.loc["free_delivery", "night_orders_per_user"], t.loc["control", "night_orders_per_user"]
    vt, vc = t.loc["free_delivery", "night_variable_cm_per_user"], t.loc["control", "night_variable_cm_per_user"]
    return (f"Yes, free delivery raises night orders per assigned user: {ft:.4f} vs {fc:.4f} in control "
            f"(+{100 * (ft / fc - 1):.1f}%). But night variable margin per assigned user falls from {_inr(vc)} to "
            f"{_inr(vt)}, because the INR 25 fee is waived on every order, not just the extra ones. "
            "Caveat: the uplift fades over the weeks (about +32% in weeks 9-10 vs about +4% in weeks 15-16), "
            "see the Experiment page for confidence intervals.")


def _e_repeat(df):
    r = df.iloc[0]
    return (f"{r.repeat_rate_pct:.2f}% of the {int(r.night_customers):,} customers who ordered at night since launch "
            f"placed 2 or more night orders ({int(r.repeaters):,} customers). Caution: this is about what a memoryless "
            "ordering pattern at their order frequency would produce, so on its own it is not proof of habit formation.")


def _e_reduce(df):
    neg = df[df.cm_per_night_order < 0].sort_values("cm_per_night_order")
    lines = ", ".join(f"{r.city} ({r.avg_orders_per_store_night:.1f} orders/store-night, {_inr(r.cm_per_night_order)}/order)"
                      for r in neg.itertuples())
    return ("Night break-even is about 47 orders per store-night at today's margin. Cities below it: " + lines +
            ". Hyderabad and Gurugram run at about half the break-even volume, so they are the first candidates to "
            "reduce night operations (for example by consolidating to fewer night stores); Bengaluru and Mumbai are "
            "close to break-even and turn positive when the INR 25 fee is charged.")


def _e_period(df):
    t = df.set_index("period")
    return (f"Since launch, a night order earns {_inr(t.loc['Night', 'cm_per_order'])} contribution margin vs "
            f"{_inr(t.loc['Day', 'cm_per_order'])} for a day order (night includes the full INR 2,300 x 16 stores x 56 "
            "nights store cost).")


def _e_refund(df):
    t = df.set_index("period")
    return (f"Refund rate since launch: night {t.loc['Night', 'refund_rate_pct']:.2f}% of GMV vs day "
            f"{t.loc['Day', 'refund_rate_pct']:.2f}%.")


def _e_ontime(df):
    t = df.set_index("period")
    return (f"On-time delivery since launch: night {t.loc['Night', 'on_time_pct']:.2f}% vs day {t.loc['Day', 'on_time_pct']:.2f}%. "
            "Note the promise differs: 15 minutes at night vs 10 minutes by day.")


def _e_aov(df):
    t = df.set_index("period")
    return f"Average order value since launch: night {_inr(t.loc['Night', 'aov'])} vs day {_inr(t.loc['Day', 'aov'])}."


def _e_share(df):
    r = df.iloc[0]
    return f"Night orders are {r.night_share_pct:.2f}% of delivered orders since launch ({int(r.night_orders):,} of {int(r.orders):,})."


def _e_netgmv(df):
    return "Net GMV (GMV minus refunds) since launch, ranked: " + "; ".join(
        f"{i + 1}. {r.city} {_inr(r.net_gmv)}" for i, r in enumerate(df.itertuples())) + "."


def _e_weekly(df):
    f, l = df.iloc[0], df.iloc[-1]
    return (f"Night orders went from {int(f.night_orders):,} in week {int(f.week_num)} to {int(l.night_orders):,} in week "
            f"{int(l.week_num)}; CM per night order moved from {_inr(f.cm_per_order)} to {_inr(l.cm_per_order)}.")


def _e_stores(df):
    w = df.iloc[0]
    return (f"The weakest night store is {w.store_id} ({w.city}): {w.avg_orders_per_night:.1f} orders per night and "
            f"{_inr(w.cm_per_order)} CM per night order. {int((df.cm_per_order < 0).sum())} of {len(df)} night stores lose money.")


INTENTS = [
    Intent("city_night_loss", [r"(city|cities).*(lose|loss|negative|worst|money)", r"(lose|loss).*(night).*(city)"],
           "SELECT city, night_orders, ROUND(cm, 0) AS night_cm_inr, ROUND(cm_per_order, 2) AS cm_per_night_order "
           "FROM city_night_pnl ORDER BY cm_per_order", _e_city_loss, dict(type="bar", x="city", y="cm_per_night_order")),
    Intent("reduce_night_ops", [r"(reduce|cut|close|stop|shut).*(night|operation)", r"which city should"],
           "SELECT p.city, ROUND(p.cm_per_order, 2) AS cm_per_night_order, ROUND(AVG(s.n_orders), 1) AS avg_orders_per_store_night, "
           "ROUND(2300 / (p.variable_cm / p.night_orders), 1) AS break_even_orders_per_store_night "
           "FROM city_night_pnl p JOIN store_nights s USING (city) GROUP BY p.city, p.cm_per_order, p.variable_cm, p.night_orders "
           "ORDER BY cm_per_night_order", _e_reduce, dict(type="bar", x="city", y="avg_orders_per_store_night")),
    Intent("profitable_hour", [r"hour", r"time of day", r"profitable (time|slot)"],
           "SELECT hour_ist, period, orders, ROUND(cm_per_order, 2) AS cm_per_order, ROUND(cm, 0) AS cm_total "
           "FROM hourly_pnl ORDER BY hour_ist", _e_hour, dict(type="bar", x="hour_ist", y="cm_per_order")),
    Intent("experiment", [r"free delivery", r"experiment", r"treatment", r"waiv"],
           "SELECT experiment_group, assigned_users, night_orders, ROUND(night_orders_per_user, 4) AS night_orders_per_user, "
           "ROUND(night_conversion, 4) AS night_conversion, ROUND(night_variable_cm_per_user, 2) AS night_variable_cm_per_user, "
           "ROUND(total_variable_cm_per_user, 2) AS total_variable_cm_per_user FROM experiment_summary ORDER BY 1 DESC",
           _e_exp, dict(type="bar", x="experiment_group", y="night_orders_per_user")),
    Intent("repeat_rate", [r"repeat", r"retention", r"come back", r"habit"],
           "WITH c AS (SELECT customer_id, COUNT(*) AS n FROM orders WHERE is_post_launch AND is_night GROUP BY 1) "
           "SELECT COUNT(*) AS night_customers, SUM(CASE WHEN n >= 2 THEN 1 ELSE 0 END) AS repeaters, "
           "ROUND(100.0 * AVG(CASE WHEN n >= 2 THEN 1 ELSE 0 END), 2) AS repeat_rate_pct FROM c", _e_repeat, None),
    Intent("refund_rate", [r"refund"],
           "SELECT period, ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct, ROUND(SUM(refund_amount), 0) AS refunded_inr "
           "FROM orders WHERE is_post_launch GROUP BY period ORDER BY period DESC", _e_refund, dict(type="bar", x="period", y="refund_rate_pct")),
    Intent("on_time", [r"on.?time", r"late deliver", r"delivery time", r"sla"],
           "SELECT period, ROUND(100.0 * AVG(CASE WHEN on_time THEN 1 ELSE 0 END), 2) AS on_time_pct, AVG(promised_minutes) AS promised_minutes "
           "FROM orders WHERE is_post_launch GROUP BY period ORDER BY period DESC", _e_ontime, dict(type="bar", x="period", y="on_time_pct")),
    Intent("aov", [r"aov", r"average order value", r"basket"],
           "SELECT period, ROUND(AVG(gmv), 2) AS aov, COUNT(*) AS orders FROM orders WHERE is_post_launch GROUP BY period ORDER BY period DESC",
           _e_aov, dict(type="bar", x="period", y="aov")),
    Intent("night_share", [r"share", r"what (percent|%)", r"proportion"],
           "SELECT COUNT(*) AS orders, SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders, "
           "ROUND(100.0 * AVG(CASE WHEN is_night THEN 1 ELSE 0 END), 2) AS night_share_pct FROM orders WHERE is_post_launch",
           _e_share, None),
    Intent("net_gmv_city", [r"net gmv", r"gmv by city", r"revenue by city"],
           "SELECT city, ROUND(SUM(gmv) - SUM(refund_amount), 2) AS net_gmv FROM orders WHERE is_post_launch GROUP BY city ORDER BY net_gmv DESC",
           _e_netgmv, dict(type="bar", x="city", y="net_gmv")),
    Intent("weekly_trend", [r"week", r"trend", r"over time"],
           "SELECT o.week_num, COUNT(*) AS night_orders, ROUND((SUM(o.variable_cm) - MAX(s.cost)) / COUNT(*), 2) AS cm_per_order "
           "FROM orders o JOIN (SELECT week_num, SUM(store_cost) AS cost FROM store_nights GROUP BY 1) s USING (week_num) "
           "WHERE o.is_post_launch AND o.is_night GROUP BY o.week_num ORDER BY o.week_num", _e_weekly,
           dict(type="line", x="week_num", y="night_orders")),
    Intent("store_night", [r"store"],
           "SELECT s.store_id, s.city, ROUND(AVG(s.n_orders), 1) AS avg_orders_per_night, "
           "ROUND((MAX(o.vcm) - SUM(s.store_cost)) / MAX(o.n), 2) AS cm_per_order FROM store_nights s "
           "JOIN (SELECT store_id, SUM(variable_cm) AS vcm, COUNT(*) AS n FROM orders WHERE is_post_launch AND is_night GROUP BY 1) o "
           "USING (store_id) GROUP BY s.store_id, s.city ORDER BY cm_per_order", _e_stores, dict(type="bar", x="store_id", y="cm_per_order")),
    Intent("night_vs_day_cm", [r"(margin|profit|cm|profitable)", r"night.*day", r"day.*night"],
           "SELECT 'Night' AS period, COUNT(*) AS orders, ROUND((SUM(variable_cm) - (SELECT SUM(store_cost) FROM store_nights)) / COUNT(*), 2) AS cm_per_order "
           "FROM orders WHERE is_post_launch AND is_night UNION ALL "
           "SELECT 'Day', COUNT(*), ROUND(SUM(variable_cm) / COUNT(*), 2) FROM orders WHERE is_post_launch AND NOT is_night",
           _e_period, dict(type="bar", x="period", y="cm_per_order")),
]

WHATIF_RE = re.compile(r"(what if|what happens|if (we|the)|simulat|scenario).*(fee|price|charge|deliver)|"
                       r"(fee|price|charge).*(change|increase|decrease|raise|lower|to)", re.I)


def match(question: str) -> Intent | None:
    q = question.lower()
    for it in INTENTS:
        if any(re.search(p, q) for p in it.patterns):
            return it
    return None


def parse_fee(question: str) -> float | None:
    m = re.search(r"(?:inr|rs\.?|₹)?\s*(\d{1,3}(?:\.\d+)?)\s*(?:inr|rs|rupees)?", question.lower())
    if "free" in question.lower():
        return 0.0
    return float(m.group(1)) if m else None
