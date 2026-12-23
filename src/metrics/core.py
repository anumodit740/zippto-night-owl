"""Shared metric engine used by the dashboard, the AI assistant and the tests.

Every KPI on the dashboard is computed by these functions on the SAME order-level table
that the SQL answers are reconciled against, so dashboard numbers reconcile by
construction (tests/test_dashboard_reconciliation.py proves it for the unfiltered view).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class Filters:
    cities: list | None = None
    date_from: pd.Timestamp | None = None
    date_to: pd.Timestamp | None = None
    weeks: list | None = None
    hour_bands: list | None = None
    periods: list | None = None            # ["Night", "Day"]
    groups: list | None = None             # experiment groups
    stores: list | None = None
    cohorts: list | None = None            # signup cohorts
    post_launch_only: bool = False


def apply_filters(o: pd.DataFrame, f: Filters) -> pd.DataFrame:
    m = pd.Series(True, index=o.index)
    if f.cities: m &= o["city"].isin(f.cities)
    if f.date_from is not None: m &= o["order_date"] >= pd.Timestamp(f.date_from)
    if f.date_to is not None: m &= o["order_date"] <= pd.Timestamp(f.date_to)
    if f.weeks: m &= o["week_num"].isin(f.weeks)
    if f.hour_bands: m &= o["hour_band"].isin(f.hour_bands)
    if f.periods: m &= o["period"].isin(f.periods)
    if f.groups: m &= o["experiment_group"].isin(f.groups)
    if f.stores: m &= o["store_id"].isin(f.stores)
    if f.cohorts: m &= o["signup_cohort"].isin(f.cohorts)
    if f.post_launch_only: m &= o["is_post_launch"]
    return o[m]


def filter_store_nights(sn: pd.DataFrame, f: Filters) -> pd.DataFrame:
    """Store-night rows matching the filters that are meaningful for a store-night
    (city, store, date, week, Night period). Used only for zero-order (unabsorbed) cost."""
    m = pd.Series(True, index=sn.index)
    if f.cities: m &= sn["city"].isin(f.cities)
    if f.stores: m &= sn["store_id"].isin(f.stores)
    if f.date_from is not None: m &= sn["night_date"] >= pd.Timestamp(f.date_from)
    if f.date_to is not None: m &= sn["night_date"] <= pd.Timestamp(f.date_to)
    if f.weeks: m &= sn["week_num"].isin(f.weeks)
    if f.periods and "Night" not in f.periods: m &= False
    if f.hour_bands and "00-04 Night" not in f.hour_bands: m &= False
    return sn[m]


def unabsorbed_cost(sn_f: pd.DataFrame, f: Filters) -> float:
    # zero-order store-night cost cannot be attributed to an experiment group or cohort
    if f.groups or f.cohorts:
        return 0.0
    return float(sn_f["unabsorbed_cost"].sum())


def kpis(o: pd.DataFrame, sn: pd.DataFrame | None = None, f: Filters | None = None) -> dict:
    f = f or Filters()
    n = len(o)
    if n == 0:
        return dict(orders=0)
    unab = unabsorbed_cost(filter_store_nights(sn, f), f) if sn is not None else 0.0
    store_cost = float(o["store_cost_alloc"].sum()) + unab
    cm = float(o["variable_cm"].sum()) - store_cost
    night = o[o["is_night"]]
    per_c = night.groupby("customer_id").size()
    ot = o["on_time"].astype(float)
    return dict(
        orders=n, gmv=float(o["gmv"].sum()), refunds=float(o["refund_amount"].sum()),
        net_gmv=float(o["gmv"].sum() - o["refund_amount"].sum()),
        discount=float(o["discount"].sum()), delivery_fee=float(o["delivery_fee"].sum()),
        net_revenue=float(o["net_revenue"].sum()), rider_cost=float(o["rider_cost"].sum()),
        packaging_cost=float(o["packaging_cost"].sum()), store_cost=store_cost,
        variable_cm=float(o["variable_cm"].sum()), cm=cm, cm_per_order=cm / n,
        aov=float(o["gmv"].mean()), night_orders=len(night),
        night_share=len(night) / n, repeat_rate=float((per_c >= 2).mean()) if len(per_c) else np.nan,
        night_customers=int(len(per_c)), on_time=float(ot.mean()),
        refund_rate=float(o["refund_amount"].sum() / o["gmv"].sum()), customers=int(o["customer_id"].nunique()),
    )


def pnl_by(o: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    g = o.groupby(keys, observed=True).agg(
        orders=("order_id", "size"), gmv=("gmv", "sum"), refunds=("refund_amount", "sum"),
        net_revenue=("net_revenue", "sum"), rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"), store_cost=("store_cost_alloc", "sum"),
        variable_cm=("variable_cm", "sum"), cm=("cm", "sum"), on_time=("on_time", "mean")).reset_index()
    g["aov"] = g["gmv"] / g["orders"]
    g["cm_per_order"] = g["cm"] / g["orders"]
    g["variable_cm_per_order"] = g["variable_cm"] / g["orders"]
    return g
