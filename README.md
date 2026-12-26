# Zippto Night Owl: are late-night orders making or losing money?

India AI Open, Round 2: Data Analyst (Gen AI). A reproducible decision-intelligence platform for Zippto's 00:00–04:00 delivery window: it goes from messy raw data to a per-city CFO decision. It includes a 15-page dashboard with a CFO Control Tower, a guarded AI CFO Copilot with an evaluation suite, an experiment readout, forecasts, a what-if simulator, and a Power BI star schema with validated DAX.

> **Answer: losing money.** Since launch, night orders lost **₹6.32 lakh in 8 weeks (−₹21.52 per order)**, while day orders earn +₹97.17. Free night delivery raised night orders by **+14.85%**, but the lift fades to about 4% and cuts night margin per user by 31%. **Recommendation:** charge ₹25 to everyone and keep Bengaluru's 4 night stores. Then pilot consolidations: Mumbai to 3 night stores, Hyderabad and Gurugram to 2 each. Modelled (hypothetical) 8-week night CM: **+₹1.70 lakh** in the base case, with a range of −₹2.08 lakh to +₹4.48 lakh, depending on how much demand follows the remaining stores.

| | |
|---|---|
| Live dashboard | *not deployed yet; see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)* |
| Final report (PDF, includes the CFO memo) | [reports/Zippto_Night_Owl_Final_Report.pdf](reports/Zippto_Night_Owl_Final_Report.pdf) |
| One-page CFO memo | [docs/CFO_MEMO.md](docs/CFO_MEMO.md) · [PDF](reports/Zippto_Night_Owl_CFO_Memo.pdf) |
| 12 answers with SQL | [docs/ANSWERS.md](docs/ANSWERS.md) |
| Recommendations + 30/60/90-day plan | [docs/BUSINESS_RECOMMENDATIONS.md](docs/BUSINESS_RECOMMENDATIONS.md) |
| Readiness (what is verified, what is not) | [FINAL_READINESS_REPORT.md](FINAL_READINESS_REPORT.md) |

## Key findings

1. **The fixed store cost is the problem.** A night order earns ₹48.71 before store cost. ₹2,300 per store-night over an average of 32.7 orders adds ₹70.23 per order. Break-even is 47 orders per store-night; 15 of the 16 night stores lose money.
2. **Hyderabad (−₹52.14/order) and Gurugram (−₹50.65) account for 84% of the loss** at about 23 orders per store-night. Bengaluru (−₹1.77) and Mumbai (−₹9.41) are close to break-even. If everyone paid ₹25, Bengaluru would be profitable with 4 stores, while Mumbai would still lose ₹8,184 per 8 weeks (modelled), so it needs 3.
3. **The experiment is valid but the lift is temporary.** No sample-ratio mismatch (p = 0.34) and balanced arms. The lift is +14.85% (CI 10.0–19.7%), but +32% in weeks 9–10 falls to +3.7% in weeks 15–16. Free delivery would need a 66% lift to pay for itself.
4. **Day margin is incremental.** The cost sheet gives day operations no fixed cost, so +₹97.17 is not a fully loaded day profit.
5. **Service quality is not the issue.** Night on-time is 80.3% vs 66.6% by day. Night AOV is lower (₹475 vs ₹575) and the refund rate higher (2.72% vs 1.81%).
6. **Cleaning changes the answer.** 30% of rows are stamped in UTC. Left unconverted, night CM looks like −₹33.33 per order, and 3,490 "night orders" appear before night delivery existed.

## The 12 answers

| # | Answer |
|---|---|
| 1 | 316,981 delivered orders |
| 2 | Net GMV since launch: Bengaluru ₹3,21,23,771.74 · Mumbai ₹2,91,64,027.49 · Gurugram ₹1,70,17,372.66 · Hyderabad ₹1,68,15,852.52 |
| 3 | Night share 16.89% (29,343 / 173,726) |
| 4 | AOV night ₹475.08 · day ₹575.30 |
| 5 | On-time night 80.31% · day 66.58% |
| 6 | CM per order night −₹21.52 · day ₹97.17 |
| 7 | Hyderabad, −₹52.14 per night order |
| 8 | Night repeat rate 85.72% (7,687 / 8,968) |
| 9 | Refund rate night 2.72% · day 1.81% |
| 10 | 3,702 duplicate rows removed |
| 11 | 102,224 UTC rows |
| 12 | Night orders per assigned user: 0.7467 (free) vs 0.6501 (control), +14.85% |

Each answer is computed by SQL from the raw table (an independent SQL cleaning path) and by the Python pipeline; all 27 checks agree.

## Architecture

```
data/raw (immutable, SHA-256 manifest)
   ├── src/cleaning/      ──► data/processed/*.parquet + audit log (every row accounted for)
   ├── sql/               ──► the same cleaning in DuckDB SQL (independent check) + q01–q12
   ├── src/economics/     order P&L, 16 stores × 56 nights grid, break-even, sensitivity, leakage
   ├── src/metrics/       12 answers: SQL vs pandas (build fails on mismatch); metric definitions
   ├── src/experiments/   ITT, Welch + delta method, Holm, bootstrap, CUPED, novelty, HTE, contamination
   ├── src/forecasting/   8 models, rolling-origin backtest, 80/95% intervals, hourly top-down
   ├── src/bonus/         what-if simulator + presets, spillover, segments, customer intelligence
   ├── src/decision/      Expand / Optimize / Maintain / Restrict per city, with confidence
   ├── src/validation/    24 data checks (a failure stops the pipeline)
   ├── powerbi/           star schema (17 tables), DAX measures, themes; 71/71 measure checks
   ├── ai_assistant/      policy check → SQL guard → read-only DuckDB sandbox; 41-question eval
   ├── src/reporting/     figures + PDF report + CFO memo
   └── dashboard/app.py   Streamlit + Plotly, 15 pages, reads only dashboard/data (committed bundle)
```

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [docs/DATA_LINEAGE.md](docs/DATA_LINEAGE.md)

**Stack:** Python 3.11 · pandas · DuckDB · SciPy / statsmodels · Plotly · Streamlit · sqlglot · Anthropic SDK (optional) · matplotlib · ReportLab · pytest

## Run it

```bash
pip install -r requirements.txt
python src/ingestion/download_raw.py   # official dataset → data/raw/ (not committed)
python run_all.py                      # 23 steps: tables, DuckDB, validation, Power BI export + DAX check, AI eval, figures, PDFs (~80 s)
python -m pytest -q                    # 82 tests
streamlit run app.py
python scripts/smoke_dashboard.py      # every page in Streamlit AppTest
python scripts/verify_fresh_clone.py   # clone HEAD without raw data: hygiene, tests, pages, AI gate
```

Dependencies are pinned exactly (`requirements.txt`; QA tools in `requirements-dev.txt`), Python 3.11. The dashboard needs no raw data: it reads the committed bundle in `dashboard/data/` (16 MB). On a fresh clone, the 26 tests that need raw data are skipped with instructions, and the other 56 pass.

**Optional LLM mode for Ask the Data:** copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY`, or set it as an environment variable or Streamlit secret. Without a key, the assistant runs in a labelled OFFLINE mode that answers from vetted queries. No key is stored in the repository.

## Dashboard

| | |
|---|---|
| ![](docs/screenshots/01_cfo_control_tower.png) | ![](docs/screenshots/02_executive_overview.png) |
| CFO Control Tower | Executive Overview |
| ![](docs/screenshots/05_profitability_intelligence.png) | ![](docs/screenshots/10_experiment.png) |
| Profitability Intelligence | Experiment Analysis |
| ![](docs/screenshots/11_whatif.png) | ![](docs/screenshots/12_forecast.png) |
| What-if Simulator | Demand Forecast |
| ![](docs/screenshots/08_customer_intelligence.png) | ![](docs/screenshots/15_ask_the_data.png) |
| Customer Intelligence | Ask the Data (AI CFO Copilot) |

There are 15 pages: CFO Control Tower, Executive Overview, Night vs Day, City Profitability, Profitability Intelligence, Hourly Unit Economics, Customer Behaviour & Retention, Customer Intelligence, Delivery Performance, Experiment Analysis, What-if Simulator, Demand Forecast, Data Quality, Metric Definitions and Ask the Data. All 15 are in `docs/screenshots/`. Filters: city, date, week, hour band, night/day, experiment group, store and cohort (pages built from validated pipeline outputs say when the filters do not apply). Every table has CSV export. A page can be deep-linked with `?page=experiment`. See `docs/DASHBOARD.md`.

## Repository map

| Path | What |
|---|---|
| `docs/DATA_DICTIONARY.md`, `docs/DATA_AUDIT.md` | Schema, definitions, every issue with counts, cleaning impact, sensitivities |
| `docs/ANSWERS.md` | 12 answers with SQL, method, query output and interpretation |
| `docs/CFO_MEMO.md` | One-page memo |
| `docs/AI_JUDGMENT.md` | Where AI was used, the real AI errors and how each was caught |
| `docs/EXPERIMENT_METHODOLOGY.md` | ITT design, integrity, HTE, novelty vs habit, contamination, evidence grading |
| `docs/BUSINESS_RECOMMENDATIONS.md` | City decisions, scenario range, kill rules, WHAT WE WOULD DO NEXT AT ZIPPTO (30/60/90) |
| `docs/RED_TEAM_REVIEW.md` | Challenges to our own conclusions, including the errors we found |
| `docs/DASHBOARD.md`, `docs/METRICS.md` | Page guide; metric definitions with DAX equivalents |
| `powerbi/` | Power BI layer: star schema export, DAX, theme, design spec, validation report (no PBIX: see its README) |
| `docs/BI_PLATFORM_EVALUATION.md` | Metabase, Superset, Tableau Public, Power BI and Streamlit compared |
| `UPGRADE_CHANGELOG.md`, `FINAL_READINESS_REPORT.md` | What changed in the upgrade; what is verified and what still needs the user |
| `docs/PRESENTATION.md`, `docs/JUDGE_QA.md` | 5-minute script, 2-minute pitch, demo order, Q&A |
| `docs/RUBRIC_MAPPING.md` | Rubric area → evidence → file → validation status |
| `reports/` | PDF report, figures, all result tables, test results |
| `notebooks/01_end_to_end_analysis.ipynb` | Executed walkthrough |

## Team

- [`sachinu25`](https://github.com/sachinu25): built the original project (pipeline, analysis, dashboard, report), 23-25 Dec 2026. Those commits keep their original author and dates.
- [`anumodit740`](https://github.com/anumodit740): publishing, deployment and updates from 26 Dec 2026.

Both used an AI coding assistant (Claude Code); see [docs/AI_JUDGMENT.md](docs/AI_JUDGMENT.md).

## Limitations

- Eight weeks of data; the experiment had not reached a steady state.
- Costs come only from the cost sheet; day operations carry no fixed cost there. Store consolidation assumes 90% of demand is retained, and each consolidation pays only above 76% (Mumbai), 85% (Hyderabad) or 89% (Gurugram) retention, so it should be piloted.
- Only ₹0 vs ₹25 was randomised; fees above ₹25 are extrapolated.
- The headline CM follows the official definition, which does not deduct refunds; refund-adjusted versions are reported alongside.
- LLM mode of the copilot is tested with a mocked model only; the 41-question evaluation runs in offline mode (no paid API calls).
- No Power BI `.pbix` file is included: Power BI Desktop was not available to build and verify one. The model, DAX and design are specified and validated in `powerbi/`.

Full list: section 15 of the PDF report.
#   z i p p t o - n i g h t - o w l  
 