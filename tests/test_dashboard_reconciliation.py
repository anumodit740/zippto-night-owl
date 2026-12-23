"""Dashboard KPIs (src.metrics.core on the dashboard bundle) == validated answers."""
import numpy as np
import pandas as pd

from src.config import ROOT
from src.metrics.core import Filters, apply_filters, kpis

D = ROOT / "dashboard" / "data"


def _load():
    o = pd.read_parquet(D / "orders.parquet")
    for c in ["city", "period", "hour_band", "experiment_group", "store_id", "signup_cohort"]:
        o[c] = o[c].astype(str)
    return o, pd.read_parquet(D / "store_nights.parquet")


def test_dashboard_matches_answers(answers):
    o, sn = _load()
    assert len(o) == answers["q01_delivered_orders"]
    f = Filters(post_launch_only=True)
    k = kpis(apply_filters(o, f), sn, f)
    assert np.isclose(100 * k["night_share"], answers["q03_night_share_pct"])
    assert np.isclose(100 * k["repeat_rate"], answers["q08_night_repeat_rate_pct"])
    fn = Filters(post_launch_only=True, periods=["Night"])
    kn = kpis(apply_filters(o, fn), sn, fn)
    assert np.isclose(kn["cm_per_order"], answers["q06_cm_per_order_night"])
    assert np.isclose(kn["aov"], answers["q04_aov_night"])
    assert np.isclose(100 * kn["on_time"], answers["q05_on_time_night_pct"])
    assert np.isclose(100 * kn["refund_rate"], answers["q09_refund_rate_night_pct"])
    fd = Filters(post_launch_only=True, periods=["Day"])
    kd = kpis(apply_filters(o, fd), sn, fd)
    assert np.isclose(kd["cm_per_order"], answers["q06_cm_per_order_day"])
    for city, v in answers["q07_night_cm_per_order_by_city"].items():
        fc = Filters(post_launch_only=True, periods=["Night"], cities=[city])
        assert np.isclose(kpis(apply_filters(o, fc), sn, fc)["cm_per_order"], v)
    for city, v in answers["q02_net_gmv_by_city"].items():
        fc = Filters(post_launch_only=True, cities=[city])
        assert np.isclose(kpis(apply_filters(o, fc), sn, fc)["net_gmv"], v, atol=0.01)


def test_filters_partition(answers):
    o, sn = _load()
    tot = kpis(apply_filters(o, Filters(post_launch_only=True)), sn)["orders"]
    parts = sum(len(apply_filters(o, Filters(post_launch_only=True, cities=[c]))) for c in o.city.unique())
    assert tot == parts
