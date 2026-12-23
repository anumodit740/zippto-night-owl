"""Sandboxed, read-only analytics database for the "Ask the Data" assistant.

* Data is loaded from the validated dashboard bundle into an in-memory DuckDB database.
* After loading, external access is disabled and the configuration is locked, so a query
  can never read or write files (read_csv, COPY, ATTACH, httpfs ... all fail), even if the
  SQL guard were bypassed. Every query also passes through ai_assistant.guard first.
* Queries are interrupted after a time limit and results are capped in rows.
"""
from __future__ import annotations

import threading
from functools import lru_cache
from pathlib import Path

import duckdb
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "dashboard" / "data"
MAX_ROWS = 1000
TIMEOUT_S = 15

TABLE_FILES = {
    "orders": "orders.parquet",
    "store_nights": "store_nights.parquet",
    "experiment_users": "experiment_users.parquet",
    "stores": "stores.parquet",
}

VIEWS = """
CREATE VIEW city_night_pnl AS
WITH o AS (SELECT city, COUNT(*) AS night_orders, SUM(gmv) AS gmv, SUM(net_revenue) AS net_revenue,
                  SUM(rider_cost) AS rider_cost, SUM(packaging_cost) AS packaging_cost,
                  SUM(variable_cm) AS variable_cm
           FROM orders WHERE is_post_launch AND is_night GROUP BY city),
     s AS (SELECT city, SUM(store_cost) AS store_cost FROM store_nights GROUP BY city)
SELECT o.*, s.store_cost, o.variable_cm - s.store_cost AS cm,
       (o.variable_cm - s.store_cost) / o.night_orders AS cm_per_order
FROM o JOIN s USING (city);

CREATE VIEW hourly_pnl AS
SELECT hour_ist, period, COUNT(*) AS orders, AVG(gmv) AS aov, SUM(net_revenue) AS net_revenue,
       SUM(rider_cost) AS rider_cost, SUM(store_cost_alloc) AS store_cost, SUM(cm) AS cm,
       AVG(cm) AS cm_per_order
FROM orders WHERE is_post_launch GROUP BY 1, 2;

CREATE VIEW experiment_summary AS
SELECT experiment_group, COUNT(*) AS assigned_users, SUM(night_orders) AS night_orders,
       AVG(night_orders) AS night_orders_per_user, AVG(night_converted) AS night_conversion,
       AVG(day_orders) AS day_orders_per_user, AVG(night_variable_cm) AS night_variable_cm_per_user,
       AVG(total_variable_cm) AS total_variable_cm_per_user
FROM experiment_users GROUP BY 1;
"""


def _obj(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for c in df.columns:
        if isinstance(df[c].dtype, pd.CategoricalDtype):
            df[c] = df[c].astype(str).astype(object)
        elif pd.api.types.is_string_dtype(df[c]) and not pd.api.types.is_object_dtype(df[c]):
            df[c] = df[c].astype(object)
    return df


@lru_cache(maxsize=1)
def get_connection() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(":memory:")
    for name, f in TABLE_FILES.items():
        df = _obj(pd.read_parquet(DATA / f))
        con.register("tmp_df", df)
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM tmp_df")
        con.unregister("tmp_df")
    rc = pd.read_csv(DATA / "cost_rider_by_hour.csv")
    con.register("tmp_df", rc)
    con.execute("CREATE TABLE rider_cost_by_hour AS SELECT * FROM tmp_df")
    con.unregister("tmp_df")
    con.execute(VIEWS)
    # sandbox: no file system / network access, configuration frozen
    con.execute("SET enable_external_access = false")
    con.execute("SET lock_configuration = true")
    return con


ALLOWED_TABLES = set(TABLE_FILES) | {"rider_cost_by_hour", "city_night_pnl", "hourly_pnl", "experiment_summary"}

_lock = threading.Lock()


def run_query(sql: str) -> pd.DataFrame:
    """Execute an ALREADY VALIDATED query with a timeout and row cap (cursor per call)."""
    con = get_connection()
    with _lock:
        cur = con.cursor()
    timer = threading.Timer(TIMEOUT_S, cur.interrupt)
    timer.start()
    try:
        df = cur.execute(sql).fetchdf()
    finally:
        timer.cancel()
        cur.close()
    return df.head(MAX_ROWS)
