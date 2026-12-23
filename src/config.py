"""Central configuration: paths, official definitions and cost parameters.

Every business constant used anywhere in the project is defined here once.
Cost parameters are *read from the supplied cost sheet*, never hard-coded.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
REPORTS_DIR = ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
TABLES_DIR = REPORTS_DIR / "tables"
DQ_DIR = REPORTS_DIR / "data_quality"
SQL_DIR = ROOT / "sql"
DB_PATH = PROCESSED_DIR / "zippto.duckdb"

# ---------------------------------------------------------------- definitions
# Official definitions from questions.md
IST_OFFSET = pd.Timedelta(hours=5, minutes=30)
NIGHT_START_HOUR = 0          # inclusive, IST
NIGHT_END_HOUR = 4            # exclusive, IST  -> night = 00:00:00 .. 03:59:59
LAUNCH_TS = pd.Timestamp("2026-09-28 00:00:00")   # IST, naive
STUDY_START = pd.Timestamp("2026-08-03 00:00:00")  # IST, Monday of week 1
STUDY_END = pd.Timestamp("2026-11-23 00:00:00")    # IST, exclusive (16 x 7 days)
N_WEEKS = 16
LAUNCH_WEEK = 9

# Canonical city names (keys are stripped + lower-cased raw spellings)
CITY_MAP = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]

HOUR_BANDS = {
    "00-04 Night": range(0, 4),
    "04-06 Early": range(4, 6),
    "06-12 Morning": range(6, 12),
    "12-17 Afternoon": range(12, 17),
    "17-22 Evening": range(17, 22),
    "22-24 Late": range(22, 24),
}


def hour_band(hour: int) -> str:
    for name, rng in HOUR_BANDS.items():
        if hour in rng:
            return name
    raise ValueError(hour)


# ---------------------------------------------------------------- cost sheet
def _cost_file(name: str) -> Path:
    """Raw copy if present; otherwise the identical copy shipped in the dashboard bundle (raw data is not committed)."""
    p = RAW_DIR / name
    return p if p.exists() else ROOT / "dashboard" / "data" / name


def load_cost_sheet() -> dict:
    with open(_cost_file("cost_sheet.json"), encoding="utf-8") as f:
        return json.load(f)


def load_rider_cost() -> pd.Series:
    df = pd.read_csv(_cost_file("cost_rider_by_hour.csv"))
    s = df.set_index("hour")["rider_cost_per_order"].astype(float)
    assert sorted(s.index.tolist()) == list(range(24)), "rider cost sheet must cover 24 hours"
    return s


_cs = load_cost_sheet()
GROSS_MARGIN = float(_cs["gross_margin_on_goods"])                 # 0.22
PACKAGING_COST = float(_cs["packaging_cost_per_order"])            # 7.0 INR
NIGHT_STORE_COST = float(_cs["night_store_cost_per_store_per_night_inr"])  # 2300 INR
