# PROJECT_STATUS

Last updated: 2026-12-23 (overnight autonomous run)

| Phase | Item | Status |
|---|---|---|
| 1 | Dataset inspection, data dictionary | DONE (docs/DATA_DICTIONARY.md pending write-up) |
| 2 | Cleaning pipeline + audit log | DONE - `python -m src.cleaning.pipeline` |
| 3 | SQL (raw->SQL cleaning path) + 12 answers + reconciliation | DONE - 27/27 checks match |
| 4 | Unit economics engine + deep dive | DONE |
| 5 | Experiment readout (ITT, CIs, Holm, CUPED, Poisson, novelty) | DONE |
| 6 | Dashboard | IN PROGRESS |
| 7 | Bonus: spillover, forecast, what-if, store-night, segmentation | DONE (analysis) |
| 8 | Ask-the-Data assistant | TODO |
| 9 | CFO memo + PDF report | TODO |
| 10 | Tests, README, judge prep, rubric map | TODO |

Environment notes: Windows Application Control blocks some native wheels on this machine
(duckdb>=1.2, jiter (anthropic SDK), statsmodels.tsa). Pinned duckdb==1.1.3; LLM calls use raw HTTPS.
