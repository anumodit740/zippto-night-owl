# Architecture

One command (`python run_all.py`) turns the raw competition files (7 data files, plus `questions.md` and a README) into every number in the dashboard, the Power BI model, the AI copilot and the PDF report. Every consumer reads the same generated tables, so the surfaces cannot disagree.

```
data/raw/ (7 data files, never modified, SHA-256 manifest)
   │
   ▼
src/cleaning/pipeline.py ── audit log (every row kept, dropped or fixed, with a reason)
   │   data/processed/orders_clean.parquet, refunds_clean.parquet, ...
   ▼
src/economics/unit_economics.py ── order-level P&L + store-night cost allocation
   │   data/processed/order_economics.parquet, store_nights.parquet
   ├──► src/metrics/build_db.py ── DuckDB: raw tables + SQL cleaning views (independent re-implementation)
   ├──► src/metrics/answers.py ── 12 brief questions, SQL vs pandas, must agree
   ├──► src/experiments/analysis.py, advanced.py ── ITT readout, balance, HTE, novelty, contamination
   ├──► src/economics/analysis.py, intelligence.py ── break-even, decomposition, sensitivity, leakage
   ├──► src/bonus/spillover.py, segmentation.py, customers.py ── spillover, RFM, validated segments
   ├──► src/forecasting/forecast.py ── 8 models, rolling-origin backtest, intervals, hourly top-down
   ├──► src/bonus/whatif.py ── simulator, named scenarios, conservative/base/optimistic presets
   └──► src/decision/recommendations.py ── Expand / Optimize / Maintain / Restrict per city
            │
            ▼  reports/tables/*.csv|json   (the single source of truth for every surface)
   ┌────────┼──────────────┬───────────────────────┬────────────────────────┐
   ▼        ▼              ▼                       ▼                        ▼
src/metrics/ src/validation/ powerbi/export_data.py  ai_assistant/eval_suite   src/reporting/
dashboard_   checks.py       star schema (17 tables) 41 questions, 20 attacks  figures + PDF report
bundle.py    24 checks,      powerbi/validate_       5 sandbox checks          + CFO memo PDF
   │         fail = stop     measures.py 71 checks
   ▼
dashboard/data/  (committed, ~16 MB, no raw files) ──► dashboard/app.py (15 Streamlit pages)
                                                  └──► ai_assistant/ (read-only DuckDB sandbox)
```

## Layers

| Layer | Code | Responsibility | Guarantees |
|---|---|---|---|
| Ingestion | `src/ingestion/` | download and load the 7 raw data files | raw files are never written to; SHA-256 manifest is checked by a test |
| Cleaning | `src/cleaning/pipeline.py` | deduplicate, fix time zones (legacy POS UTC rows), normalise cities, flag tests and cancellations | every raw row is accounted for in `reports/data_quality/audit_log.csv` |
| Economics | `src/economics/` | order P&L, store-night allocation, break-even, sensitivity | totals reconcile to the cost sheet to the rupee |
| Analysis engines | `src/experiments/`, `src/forecasting/`, `src/bonus/`, `src/decision/` | experiment, forecast, customers, simulator, recommendations | each writes its outputs to `reports/tables/`, nothing else |
| Validation | `src/validation/checks.py`, `powerbi/validate_measures.py`, `ai_assistant/eval_suite.py` | cross-checks between independent implementations | a failing check stops `run_all.py` |
| Serving | `src/metrics/dashboard_bundle.py`, `dashboard/app.py`, `ai_assistant/`, `powerbi/` | dashboard, copilot, Power BI layer | read-only: none of them recompute business logic of their own |
| Reporting | `src/reporting/` | figures, final report PDF, CFO memo PDF | built from the same tables |

## Design decisions

- **Two implementations of the core numbers.** Cleaning and the 12 answers exist once in pandas and once in DuckDB SQL; `answers.py` fails unless they match. The Power BI DAX measures are emulated in pandas and checked against both (`powerbi/validation_report.md`).
- **Labelled evidence.** Every figure in the Control Tower is tagged OBSERVED, CAUSAL, FORECAST or HYPOTHETICAL. Simulator output is never mixed into observed tables.
- **The dashboard reads a bundle, not the raw data.** `dashboard/data/` is committed so Streamlit Cloud and a fresh clone run without the restricted raw files. Bundle contents are derived (cleaned orders with pseudonymous ids, aggregates, model outputs).
- **The AI copilot cannot touch files or the network.** DuckDB runs in memory with `enable_external_access=false`, a 1 GB memory limit and 2 threads, and the configuration is locked. Queries pass a policy check, then a SQL guard (single SELECT, whitelisted tables and real columns only, no system functions, LIMIT ≤ 1000). See [AI_JUDGMENT.md](AI_JUDGMENT.md) and `reports/ai_eval_report.md`.
- **Offline first.** Without `ANTHROPIC_API_KEY` the copilot answers from a vetted query library and says so. With a key it writes SQL with Claude, and the same guard and a numeric grounding check apply.
- **Fail loudly.** `run_all.py` stops at the first failed step and writes `reports/pipeline_profile.json` (time and memory per step) and a log in `reports/logs/`.

## Runtime profile (last full run)

`run_all.py`: 23 steps, about 80 s, peak resident memory about 1.0 GB on a Windows laptop (Python 3.11.9). Per-step figures are in `reports/pipeline_profile.json`.

## Related documents

[DATA_LINEAGE.md](DATA_LINEAGE.md) · [DATA_AUDIT.md](DATA_AUDIT.md) · [METRICS.md](METRICS.md) · [EXPERIMENT_METHODOLOGY.md](EXPERIMENT_METHODOLOGY.md) · [DASHBOARD.md](DASHBOARD.md) · [../powerbi/README.md](../powerbi/README.md) · [DEPLOYMENT.md](DEPLOYMENT.md)
