# Upgrade changelog: analysis → decision-intelligence platform

The original competition build (23 Dec 2026) was extended on 25 Dec 2026 without replacing any working feature. All 11 original dashboard pages, the 12 answers, the SQL/pandas reconciliation and the original tests are still there and still pass.

## Features added

| Area | Added | Where |
|---|---|---|
| BI engine | Profitability intelligence: break-even per store, marginal CM of one more order, fixed-cost share, rider-cost sensitivity, CM decomposition, discount and refund leakage, city × hour and store × hour CM, customer value concentration | `src/economics/intelligence.py` |
| Experiment | Integrity checks (duplicates, assignment day, fee as assigned), HTE by city, tenure and customer type with Cochran's Q and Holm across dimensions, conversion vs frequency decomposition, contamination sensitivity, evidence ledger (causal / descriptive / not supported) | `src/experiments/advanced.py`, `docs/EXPERIMENT_METHODOLOGY.md` |
| Forecast | 7-day moving average and Holt-Winters models (8 in total), bias metric, empirical interval coverage, hourly top-down forecast with its own backtest | `src/forecasting/forecast.py` |
| What-if | Packaging, discount and customer-retention levers; break-even and orders per store-night outputs; conservative/base/optimistic presets; recommended-plan scenario H | `src/bonus/whatif.py` |
| Decisions | Recommendation engine: Expand / Optimize / Maintain / Restrict per city, with confidence, store count, retention break-even, evidence and assumptions | `src/decision/recommendations.py` |
| Customers | Rule-based segments defined on weeks 1–14 and validated on weeks 15–16, segment stability, night cohort retention, k-means check (silhouette 0.35, so rules are used instead of clusters), Poisson goodness-of-fit for the repeat rate | `src/bonus/customers.py` |
| Validation | 24-check data validation framework that stops the pipeline on failure; per-step time and memory profile | `src/validation/checks.py`, `reports/data_quality/validation_report.md`, `reports/pipeline_profile.json` |
| Metrics | Metric catalogue with definition, formula, grain, DAX and source for every KPI | `src/metrics/definitions.py`, `docs/METRICS.md` |
| Dashboard | 4 new pages: CFO Control Tower, Profitability Intelligence, Customer Intelligence, Metric Definitions (15 in total) | `dashboard/app.py` |
| AI copilot | Policy layer (refuse / clarify / answer), schema-checked guard, 7 new CFO intents, provenance on every answer, 41-question evaluation suite run on every build | `ai_assistant/policy.py`, `guard.py`, `offline.py`, `eval_suite.py` |
| Power BI | Star schema export (17 tables), DAX measures, light and dark themes, data model and design spec, pandas emulation of the measures validated against SQL and Python (71/71), BI platform evaluation | `powerbi/`, `docs/BI_PLATFORM_EVALUATION.md` |
| Reliability | Exact dependency pins, dev requirements, `.python-version`, fresh-clone check, AppTest smoke script, screenshot script | `requirements*.txt`, `scripts/` |
| Docs | Architecture, data lineage, experiment methodology, dashboard guide, business recommendations with the 30/60/90-day plan, red-team review, this changelog, readiness report | `docs/`, root |

## Features improved

- **Recommendation changed after review:** Mumbai moved from "keep 4 night stores" to "Optimize: 3 stores". The earlier advice rested on a misread paid-arm metric (`docs/RED_TEAM_REVIEW.md` #1). The plan's modelled 8-week night CM moved from +₹0.92 L to +₹1.70 L (base), now shown with its range (−₹2.08 L to +₹4.48 L).
- Executive Overview text is generated from the recommendation table instead of being hand-written.
- Experiment page: new HTE, decomposition and evidence, and integrity and contamination tabs.
- What-if page: extra levers, a second KPI row, the presets chart and table.
- Forecast page: hourly section.
- Ask page: 9 CFO suggestion buttons, answer status (answered / refused / clarify), a provenance expander, formatted SQL.
- Sidebar: data freshness, validation status, memo and report PDF downloads. Each page runs inside an error boundary, and filtered pages show empty states.
- Charts: categorical hour axes (the 04:00–05:59 gap is visible), blank cells instead of "NaN" in cohort heatmaps, whole-rupee labels for large values, legends that no longer overlap the bars.
- SQL guard: column whitelist, no comments, file paths or URLs, system-information functions blocked, LIMIT ≤ 1000 also on UNION, raw ids blocked in output.
- Offline copilot: removed a false claim (Mumbai positive at ₹25) and other hard-coded numbers; derived values are computed in SQL so they can be grounded.
- Final report and memo: updated plan, range, kill rule, day-CM caveat, copilot and dashboard sections; the memo still fits one page.
- `run_all.py`: 23 steps (was 13), including validation, the Power BI export and DAX check, the AI evaluation gate and a final refresh of the dashboard bundle.

## Tests and results (all executed on 25 Dec 2026)

| Check | Result |
|---|---|
| pytest | 82 passed (was 52) |
| `run_all.py` from scratch (processed data deleted) | 23/23 steps OK, 79 s, peak memory about 1.06 GB; tables reproduced byte for byte |
| Data validation | 24/24 |
| Power BI DAX emulation | 71/71 |
| AI evaluation | 41/41 questions, 20/20 attacks, 5/5 sandbox |
| Dashboard AppTest | 15/15 pages, plus all 9 copilot suggestions |
| Fresh clone | hygiene OK; 56 passed, 26 skipped; 15/15 pages; AI gate OK |
| Notebook | re-executed, 0 errors |

## Limitations

See `FINAL_READINESS_REPORT.md`. In short: no PBIX file; LLM mode is not run against the live API; not deployed; demand retention after consolidation is unobserved; fees above ₹25 are extrapolated; day fixed costs are unknown.

## Deployment requirements

Python 3.11 and `requirements.txt` (exact pins). Streamlit Cloud main file: `dashboard/app.py`. No secrets are required; `ANTHROPIC_API_KEY` is optional (LLM mode). Steps: `docs/DEPLOYMENT.md`.

## Rubric mapping and next steps

Rubric: `docs/RUBRIC_MAPPING.md`. Next steps for Zippto: `docs/BUSINESS_RECOMMENDATIONS.md` → "WHAT WE WOULD DO NEXT AT ZIPPTO".
