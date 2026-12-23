"""Bonus C - What-if simulator for night operations (8-week horizon, same as the observed window).

OBSERVED inputs (from cleaned data, since launch, per city):
  assigned users per arm, night orders per user at fee INR 0 (free_delivery arm) and INR 25 (control),
  AOV, discount rate, hour mix of night orders, 4 night stores per city, 56 nights.
HYPOTHETICAL assumptions (explicit parameters, all labelled in the UI):
  * Fee response is linear between the two observed fee points (INR 0 and INR 25):
        rate(F) = rate_25 * (1 + L * (25 - F) / 25),   L = observed lift of INR 0 vs INR 25.
    Fees above INR 25 are an extrapolation (flagged). L can be the full-window lift (+14.9%)
    or the steady-state lift of weeks 15-16 (+3.7%) - the novelty analysis favours the latter.
  * Store consolidation keeps `demand_retention` of a city's orders (default 90%).
  * Shorter operating hours lose the orders of the closed hours; store cost scales with hours
    open (pro-rata) unless `store_cost_fixed_per_night` is True.
  * AOV and discount rate do not respond to the fee (the experiment found no AOV effect).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from src.config import (CITIES, GROSS_MARGIN, NIGHT_STORE_COST, PACKAGING_COST, PROCESSED_DIR,
                        load_rider_cost)

NIGHTS = 56
OBS_FEE = 25.0


def baseline_inputs(econ: pd.DataFrame | None = None, users: pd.DataFrame | None = None) -> dict:
    if econ is None:
        econ = pd.read_parquet(PROCESSED_DIR / "order_economics.parquet")
    if users is None:
        users = pd.read_parquet(PROCESSED_DIR / "dim_experiment_assignment.parquet").merge(
            pd.read_parquet(PROCESSED_DIR / "dim_customers.parquet"), on="customer_id")
    pn = econ[econ.is_post_launch & econ.is_night]
    out = {}
    nusers = users.groupby(["city", "experiment_group"]).size()
    for c in CITIES:
        d = pn[pn.city == c]
        n_free, n_ctrl = int(nusers[(c, "free_delivery")]), int(nusers[(c, "control")])
        o_free = int((d.experiment_group == "free_delivery").sum())
        o_ctrl = int((d.experiment_group == "control").sum())
        out[c] = dict(users_free=n_free, users_ctrl=n_ctrl,
                      rate_free=o_free / n_free, rate_ctrl=o_ctrl / n_ctrl,
                      aov=float(d.gmv.mean()), disc_rate=float(d.discount.sum() / d.gmv.sum()),
                      hour_mix=(d.hour_ist.value_counts(normalize=True).reindex(range(4)).fillna(0)).to_dict(),
                      stores=int(d.store_id.nunique()), observed_orders=len(d),
                      observed_cm=float(d.variable_cm.sum() - d.store_id.nunique() * NIGHTS * NIGHT_STORE_COST))
    tot_free = sum(v["rate_free"] * v["users_free"] for v in out.values())
    tot_ctrl = sum(v["rate_ctrl"] * v["users_ctrl"] for v in out.values())
    out["_pooled_lift"] = (tot_free / sum(v["users_free"] for k, v in out.items() if not k.startswith("_"))) / \
                          (tot_ctrl / sum(v["users_ctrl"] for k, v in out.items() if not k.startswith("_"))) - 1
    return out


@dataclass
class Scenario:
    fee: float = 25.0                      # night fee charged to paying users (INR)
    share_free: float | None = None        # share of users with free night delivery; None = as observed (~50%)
    lift_basis: str = "full"               # 'full' (+14.9%), 'steady' (weeks 15-16) or 'city'
    steady_lift: float = 0.0367            # weeks 15-16 lift from the experiment
    rider_cost_change_pct: float = 0.0
    demand_change_pct: float = 0.0         # exogenous demand shock
    store_cost_per_night: float = NIGHT_STORE_COST
    stores: dict = field(default_factory=dict)      # city -> number of night stores (default observed 4)
    demand_retention: float = 0.90         # share of orders kept when a city consolidates stores
    hours_open: dict = field(default_factory=dict)  # city -> list of night hours open (default 0-3)
    store_cost_fixed_per_night: bool = False
    cities_open: list = field(default_factory=lambda: list(CITIES))


def simulate(sc: Scenario, base: dict | None = None) -> pd.DataFrame:
    base = base or baseline_inputs()
    rider = load_rider_cost()
    rows = []
    for c in CITIES:
        b = base[c]
        if c not in sc.cities_open:
            rows.append(dict(city=c, open=False, night_orders=0, variable_cm=0, store_cost=0, cm=0,
                             cm_per_order=np.nan, orders_per_store_night=0, fee_revenue=0, stores=0))
            continue
        L = {"full": base["_pooled_lift"], "steady": sc.steady_lift,
             "city": b["rate_free"] / b["rate_ctrl"] - 1}[sc.lift_basis]
        r_paid = b["rate_ctrl"] * max(0.0, 1 + L * (OBS_FEE - sc.fee) / OBS_FEE)
        r_free = b["rate_ctrl"] * (1 + L)
        if sc.share_free is None:
            n_free, n_paid = b["users_free"], b["users_ctrl"]
            if sc.lift_basis == "full" and sc.fee == OBS_FEE:   # reproduce observed exactly
                r_free = b["rate_free"]; r_paid = b["rate_ctrl"]
        else:
            n = b["users_free"] + b["users_ctrl"]
            n_free, n_paid = sc.share_free * n, (1 - sc.share_free) * n
        hours = sc.hours_open.get(c, [0, 1, 2, 3])
        hmix = {h: b["hour_mix"].get(h, 0) for h in hours}
        hshare = sum(hmix.values())
        stores_obs = b["stores"]
        stores = sc.stores.get(c, stores_obs)
        retention = 1.0 if stores >= stores_obs else sc.demand_retention
        mult = (1 + sc.demand_change_pct / 100) * hshare * retention
        o_free, o_paid = n_free * r_free * mult, n_paid * r_paid * mult
        orders = o_free + o_paid
        rider_po = (sum(rider[h] * w for h, w in hmix.items()) / hshare if hshare else 0) * (1 + sc.rider_cost_change_pct / 100)
        goods = GROSS_MARGIN * b["aov"] * (1 - b["disc_rate"])
        vcm = orders * (goods - rider_po - PACKAGING_COST) + o_paid * sc.fee
        cost_scale = 1.0 if sc.store_cost_fixed_per_night else len(hours) / 4
        store_cost = stores * NIGHTS * sc.store_cost_per_night * cost_scale if stores > 0 else 0
        cm = vcm - store_cost
        rows.append(dict(city=c, open=True, stores=stores, night_orders=orders, variable_cm=vcm,
                         store_cost=store_cost, cm=cm, cm_per_order=cm / orders if orders else np.nan,
                         orders_per_store_night=orders / (stores * NIGHTS) if stores else 0,
                         fee_revenue=o_paid * sc.fee, lift_used=L))
    df = pd.DataFrame(rows)
    tot = dict(city="TOTAL", open=bool(df.open.any()), stores=df.stores.sum(), night_orders=df.night_orders.sum(),
               variable_cm=df.variable_cm.sum(), store_cost=df.store_cost.sum(), cm=df.cm.sum(),
               fee_revenue=df.fee_revenue.sum())
    tot["cm_per_order"] = tot["cm"] / tot["night_orders"] if tot["night_orders"] else np.nan
    tot["orders_per_store_night"] = tot["night_orders"] / (tot["stores"] * NIGHTS) if tot["stores"] else 0
    return pd.concat([df, pd.DataFrame([tot])], ignore_index=True)


def recommended_scenarios(base: dict | None = None) -> pd.DataFrame:
    base = base or baseline_inputs()
    scen = {
        "A. As observed (50% free, INR 25 fee)": Scenario(),
        "B. Stop free delivery (all pay INR 25), steady-state lift": Scenario(share_free=0.0, lift_basis="steady"),
        "C. All free delivery (full lift)": Scenario(share_free=1.0),
        "D. All pay INR 25 + HYD/GUR consolidate to 2 stores": Scenario(
            share_free=0.0, lift_basis="steady", stores={"Hyderabad": 2, "Gurugram": 2}),
        "E. D + HYD/GUR close 03:00-04:00": Scenario(
            share_free=0.0, lift_basis="steady", stores={"Hyderabad": 2, "Gurugram": 2},
            hours_open={"Hyderabad": [0, 1, 2], "Gurugram": [0, 1, 2]}),
        "F. All pay INR 25, close HYD/GUR nights": Scenario(
            share_free=0.0, lift_basis="steady", cities_open=["Bengaluru", "Mumbai"]),
        "G. Stop night operations everywhere": Scenario(cities_open=[]),
    }
    rows = []
    for k, s in scen.items():
        r = simulate(s, base).set_index("city")
        row = dict(scenario=k, night_orders=r.loc["TOTAL", "night_orders"], night_cm_8wk=r.loc["TOTAL", "cm"],
                   cm_per_order=r.loc["TOTAL", "cm_per_order"])
        for c in CITIES:
            row[f"cm_{c}"] = r.loc[c, "cm"]
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    b = baseline_inputs()
    print("pooled lift", b["_pooled_lift"])
    print(simulate(Scenario(), b).round(2))
    print(recommended_scenarios(b).round(0).to_string())
