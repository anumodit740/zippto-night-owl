"""Build the small, self-contained data bundle the dashboard and AI assistant read
(dashboard/data/). It is derived data only and is committed so the Streamlit app can be
deployed without the raw competition files.
"""
from __future__ import annotations

import json
import shutil

import pandas as pd

from src.config import DQ_DIR, LAUNCH_TS, PROCESSED_DIR, ROOT, TABLES_DIR

OUT = ROOT / "dashboard" / "data"

ORDER_COLS = ["order_id", "customer_id", "store_id", "city", "order_ts_ist", "order_date", "hour_ist",
              "hour_band", "period", "is_night", "is_post_launch", "week_num", "experiment_group",
              "promo_code", "gmv", "discount", "delivery_fee", "refund_amount", "goods_margin", "net_revenue",
              "rider_cost", "packaging_cost", "variable_cm", "store_cost_alloc", "cm", "promised_minutes",
              "delivered_minutes", "on_time", "signup_cohort"]


def cohort(signup: pd.Series) -> pd.Series:
    days = (LAUNCH_TS - signup).dt.days
    return pd.cut(days, [-1, 90, 180, 365, 10_000], labels=["<3m", "3-6m", "6-12m", "12m+"]).astype(str)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    e = pd.read_parquet(PROCESSED_DIR / "order_economics.parquet")
    e["signup_cohort"] = cohort(e["signup_date"])
    e["on_time"] = e["on_time"].astype(bool)
    o = e[ORDER_COLS].copy()
    for c in ["order_id", "customer_id"]:
        o[c] = o[c].astype(str)
    for c in ["store_id", "city", "hour_band", "period", "experiment_group", "promo_code", "signup_cohort"]:
        o[c] = o[c].astype("category")
    o["hour_ist"] = o["hour_ist"].astype("int8"); o["week_num"] = o["week_num"].astype("int8")
    o.to_parquet(OUT / "orders.parquet", index=False, compression="zstd")
    pd.read_parquet(PROCESSED_DIR / "store_nights.parquet").to_parquet(OUT / "store_nights.parquet", index=False)
    pd.read_parquet(PROCESSED_DIR / "store_night_pnl.parquet").to_parquet(OUT / "store_night_pnl.parquet", index=False)
    u = pd.read_parquet(PROCESSED_DIR / "experiment_users.parquet")
    keep = ["customer_id", "experiment_group", "city", "signup_cohort", "pre_orders", "pre_gmv", "pre_active",
            "night_orders", "day_orders", "total_orders", "night_gmv", "night_net_revenue", "night_variable_cm",
            "total_net_revenue", "total_variable_cm", "night_converted", "night_repeat", "night_active_w9_12",
            "night_active_w13_16"]
    u[keep].to_parquet(OUT / "experiment_users.parquet", index=False, compression="zstd")
    pd.read_parquet(PROCESSED_DIR / "experiment_weekly_panel.parquet").to_parquet(
        OUT / "experiment_weekly_panel.parquet", index=False, compression="zstd")
    pd.read_parquet(PROCESSED_DIR / "night_segments.parquet").to_parquet(OUT / "night_segments.parquet", index=False)
    pd.read_parquet(PROCESSED_DIR / "dim_stores.parquet").to_parquet(OUT / "stores.parquet", index=False)
    for f in TABLES_DIR.glob("*.csv"):
        shutil.copy(f, OUT / f.name)
    for f in TABLES_DIR.glob("*.json"):
        shutil.copy(f, OUT / f.name)
    shutil.copy(DQ_DIR / "audit_log.csv", OUT / "audit_log.csv")
    shutil.copy(DQ_DIR / "cleaning_summary.json", OUT / "cleaning_summary.json")
    if (DQ_DIR / "validation_report.json").exists():
        shutil.copy(DQ_DIR / "validation_report.json", OUT / "validation_report.json")
    cf = PROCESSED_DIR / "customer_features.parquet"
    if cf.exists():
        pd.read_parquet(cf).to_parquet(OUT / "customer_features.parquet", index=False, compression="zstd")
    for pdf in ["Zippto_Night_Owl_Final_Report.pdf", "Zippto_Night_Owl_CFO_Memo.pdf"]:
        if (ROOT / "reports" / pdf).exists():
            shutil.copy(ROOT / "reports" / pdf, OUT / pdf)
    manifest = json.loads((DQ_DIR / "raw_manifest.json").read_text())
    (OUT / "build_info.json").write_text(json.dumps(dict(
        built_at_utc=pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M UTC"),
        data_from=str(e.order_date.min().date()), data_through=str(e.order_date.max().date()),
        delivered_orders=int(len(e)), launch=str(LAUNCH_TS.date()),
        raw_files=len(manifest) if isinstance(manifest, (list, dict)) else None,
        source="official Zippto Night Owl dataset v1.1, cleaned by src/cleaning/pipeline.py"), indent=2))
    shutil.copy(ROOT / "data" / "raw" / "cost_rider_by_hour.csv", OUT / "cost_rider_by_hour.csv")
    shutil.copy(ROOT / "data" / "raw" / "cost_sheet.json", OUT / "cost_sheet.json")
    sizes = {p.name: p.stat().st_size for p in OUT.iterdir()}
    return sum(sizes.values()) / 1e6


def refresh_artifacts() -> int:
    """Last pipeline step: copy the files produced AFTER the bundle was built (validation report, AI
    evaluation results, Power BI validation, PDFs, final tables) so the dashboard never shows a previous
    run's versions."""
    n = 0
    for src in [DQ_DIR / "validation_report.json", ROOT / "reports" / "ai_eval_results.json",
                ROOT / "powerbi" / "validation_results.json",
                ROOT / "reports" / "Zippto_Night_Owl_Final_Report.pdf", ROOT / "reports" / "Zippto_Night_Owl_CFO_Memo.pdf",
                *TABLES_DIR.glob("*.csv"), *TABLES_DIR.glob("*.json")]:
        if src.exists():
            dst = OUT / ("powerbi_validation_results.json" if src.parent.name == "powerbi" else src.name)
            shutil.copy(src, dst)
            n += 1
    return n


if __name__ == "__main__":
    build()
