"""Reproduce every number in the project from the raw files.

    python src/ingestion/download_raw.py   # once, if data/raw/*.csv are missing
    python run_all.py                      # ~2-3 minutes
    python -m pytest -q                    # 51 tests
"""
import time

from src.bonus import segmentation, spillover, whatif
from src.config import TABLES_DIR
from src.cleaning import pipeline
from src.economics import analysis as econ_analysis
from src.economics import unit_economics
from src.experiments import analysis as experiment
from src.forecasting import forecast
from src.metrics import answers, build_db, dashboard_bundle

STEPS = [
    ("1. cleaning pipeline + audit log", lambda: pipeline.run(verbose=False)),
    ("2. unit economics + store-night allocation", lambda: unit_economics.run(verbose=False)),
    ("3. DuckDB database (raw + SQL cleaning views)", build_db.build),
    ("4. 12 answers: SQL vs pandas reconciliation", lambda: answers.run(verbose=False)),
    ("5. experiment readout", lambda: experiment.run(verbose=False)),
    ("6. unit-economics deep dive + cleaning impact", lambda: econ_analysis.run(verbose=False)),
    ("7. bonus: spillover", lambda: spillover.run(verbose=False)),
    ("8. bonus: segmentation", lambda: segmentation.run(verbose=False)),
    ("9. bonus: 4-week forecast", lambda: forecast.run(verbose=False)),
    ("10. bonus: what-if scenarios", lambda: whatif.recommended_scenarios().to_csv(TABLES_DIR / "whatif_scenarios.csv", index=False)),
    ("11. dashboard data bundle", dashboard_bundle.build),
    ("12. report figures", lambda: __import__("src.reporting.figures", fromlist=["run"]).run()),
    ("13. PDF report + CFO memo PDF", lambda: __import__("src.reporting.build_report", fromlist=["build"]).build()),
]

if __name__ == "__main__":
    t0 = time.time()
    for name, fn in STEPS:
        t = time.time(); fn(); print(f"[ok] {name}  ({time.time() - t:.1f}s)")
    print(f"done in {time.time() - t0:.0f}s")
