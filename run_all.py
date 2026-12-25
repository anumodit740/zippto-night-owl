"""Reproduce every number in the project from the raw files.

    python src/ingestion/download_raw.py   # once, if data/raw/*.csv are missing
    python run_all.py                      # full rebuild (~1-2 minutes); exits non-zero on any failure
    python run_all.py --skip-report        # skip figures + PDFs
    python -m pytest -q                    # automated tests

Every step is logged (console + reports/logs/pipeline.log, git-ignored) and profiled
(wall time, peak resident memory) into reports/pipeline_profile.json.
"""
from __future__ import annotations

import json
import logging
import sys
import time
from importlib import import_module

from src.config import REPORTS_DIR, TABLES_DIR

LOG_DIR = REPORTS_DIR / "logs"


def _whatif():
    w = import_module("src.bonus.whatif")
    base = w.baseline_inputs()
    w.recommended_scenarios(base).to_csv(TABLES_DIR / "whatif_scenarios.csv", index=False)
    w.scenario_presets(base).to_csv(TABLES_DIR / "whatif_presets.csv", index=False)


def _call(module, fn="run", **kw):
    return lambda: getattr(import_module(module), fn)(**kw)


STEPS = [
    ("cleaning pipeline + audit log", _call("src.cleaning.pipeline", verbose=False)),
    ("unit economics + store-night allocation", _call("src.economics.unit_economics", verbose=False)),
    ("DuckDB database (raw + SQL cleaning views)", _call("src.metrics.build_db", "build")),
    ("12 answers: SQL vs pandas reconciliation", _call("src.metrics.answers", verbose=False)),
    ("experiment readout", _call("src.experiments.analysis", verbose=False)),
    ("advanced experiment science (HTE, contamination, evidence)", _call("src.experiments.advanced", verbose=False)),
    ("unit-economics deep dive + cleaning impact", _call("src.economics.analysis", verbose=False)),
    ("profitability intelligence engine", _call("src.economics.intelligence", verbose=False)),
    ("spillover", _call("src.bonus.spillover", verbose=False)),
    ("night segmentation (RFM)", _call("src.bonus.segmentation", verbose=False)),
    ("customer intelligence (validated segments, cohorts, clustering)", _call("src.bonus.customers", verbose=False)),
    ("forecast: daily, city, hourly + backtest", _call("src.forecasting.forecast", verbose=False)),
    ("what-if scenarios + presets", _whatif),
    ("city recommendation engine", _call("src.decision.recommendations", verbose=False)),
    ("metric definitions doc", _call("src.metrics.definitions", "write_docs")),
    ("dashboard data bundle", _call("src.metrics.dashboard_bundle", "build")),
    ("data validation framework", _call("src.validation.checks", verbose=False)),
    ("Power BI star-schema export", _call("powerbi.export_data", "export", verbose=False)),
    ("Power BI DAX measure validation (emulated vs SQL/Python)", _call("powerbi.validate_measures", "validate")),
    ("AI copilot evaluation suite (offline, guard, sandbox)", _call("ai_assistant.eval_suite", "gate")),
    ("report figures", _call("src.reporting.figures")),
    ("PDF report + CFO memo PDF", _call("src.reporting.build_report", "build")),
    ("refresh dashboard bundle with final reports and PDFs", _call("src.metrics.dashboard_bundle", "refresh_artifacts")),
]
REPORT_STEPS = {"report figures", "PDF report + CFO memo PDF"}


def _rss_mb() -> float | None:
    try:
        import psutil
        return psutil.Process().memory_info().rss / 1e6
    except Exception:
        return None


def main(argv: list[str]) -> int:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(sys.stdout),
                                  logging.FileHandler(LOG_DIR / "pipeline.log", mode="w", encoding="utf-8")])
    log = logging.getLogger("run_all")
    skip_report = "--skip-report" in argv
    prof, t0, peak = [], time.time(), 0.0
    for i, (name, fn) in enumerate(STEPS, 1):
        if skip_report and name in REPORT_STEPS:
            continue
        t = time.time()
        try:
            fn()
        except Exception:
            log.exception("step %d failed: %s", i, name)
            prof.append(dict(step=i, name=name, seconds=round(time.time() - t, 2), status="FAILED"))
            (REPORTS_DIR / "pipeline_profile.json").write_text(json.dumps(prof, indent=2))
            return 1
        rss = _rss_mb()
        peak = max(peak, rss or 0)
        prof.append(dict(step=i, name=name, seconds=round(time.time() - t, 2), rss_mb=round(rss, 1) if rss else None,
                         status="ok"))
        log.info("[ok] %2d. %s (%.1fs)", i, name, time.time() - t)
    total = round(time.time() - t0, 1)
    (REPORTS_DIR / "pipeline_profile.json").write_text(json.dumps(
        dict(total_seconds=total, peak_rss_mb=round(peak, 1), steps=prof), indent=2))
    log.info("done in %.0fs, peak memory %.0f MB", total, peak)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
