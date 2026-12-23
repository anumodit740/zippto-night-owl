import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
P = ROOT / "data" / "processed"


def _need(path):
    if not path.exists():
        pytest.skip(f"{path} missing - run `python run_all.py` first")


@pytest.fixture(scope="session")
def econ():
    _need(P / "order_economics.parquet")
    return pd.read_parquet(P / "order_economics.parquet")


@pytest.fixture(scope="session")
def orders_clean():
    _need(P / "orders_clean.parquet")
    return pd.read_parquet(P / "orders_clean.parquet")


@pytest.fixture(scope="session")
def store_nights():
    _need(P / "store_nights.parquet")
    return pd.read_parquet(P / "store_nights.parquet")


@pytest.fixture(scope="session")
def answers():
    p = ROOT / "reports" / "tables" / "answers.json"
    _need(p)
    return json.loads(p.read_text())


@pytest.fixture(scope="session")
def summary():
    p = ROOT / "reports" / "data_quality" / "cleaning_summary.json"
    _need(p)
    return json.loads(p.read_text())


DATA_MODULES = {"test_cleaning", "test_economics", "test_questions_reconciliation", "test_whatif"}


def pytest_collection_modifyitems(config, items):
    """On a fresh clone (raw data not committed) skip data-dependent tests with instructions."""
    if (ROOT / "data/raw/orders.csv").exists() and (P / "order_economics.parquet").exists():
        return
    skip = pytest.mark.skip(reason="raw data missing: run `python src/ingestion/download_raw.py` then `python run_all.py`")
    for it in items:
        if it.module.__name__.split(".")[-1] in DATA_MODULES:
            it.add_marker(skip)
