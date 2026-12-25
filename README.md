# Zippto Night Owl: are late-night orders making or losing money?

India AI Open, Round 2: Data Analyst (Gen AI). A reproducible analysis of Zippto's 00:00–04:00 delivery window, from messy raw data to a CFO recommendation. It includes an interactive dashboard and a sandboxed "Ask the Data" AI assistant.

> **Answer: losing money.** Since launch, night orders lost **₹6.32 lakh in 8 weeks (−₹21.52 per order)**, while day orders earn +₹97.17. Free night delivery raised night orders by **+14.85%**, but the lift fades to about 4% and cuts night margin per user by 31%. **Recommendation:** charge ₹25 to everyone, keep Bengaluru and Mumbai nights, and pilot consolidating Hyderabad and Gurugram to 2 night stores each.

| | |
|---|---|
| Live dashboard | *not deployed yet; see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)* |
| Final report (PDF, includes the CFO memo) | [reports/Zippto_Night_Owl_Final_Report.pdf](reports/Zippto_Night_Owl_Final_Report.pdf) |
| One-page CFO memo | [docs/CFO_MEMO.md](docs/CFO_MEMO.md) · [PDF](reports/Zippto_Night_Owl_CFO_Memo.pdf) |
| 12 answers with SQL | [docs/ANSWERS.md](docs/ANSWERS.md) |

## Key findings

1. **The fixed store cost is the problem.** A night order earns ₹48.71 before store cost. ₹2,300 per store-night over an average of 32.7 orders adds ₹70.23 per order. Break-even is 47 orders per store-night; 15 of the 16 night stores lose money.
2. **Hyderabad (−₹52.14/order) and Gurugram (−₹50.65) account for 84% of the loss** at about 22 orders per store-night. Bengaluru (−₹1.77) and Mumbai (−₹9.41) are close to break-even, and positive when customers pay the ₹25 fee.
3. **The experiment is valid but the lift is temporary.** No sample-ratio mismatch (p = 0.34) and balanced arms. The lift is +14.85% (CI 10.0–19.7%), but +32% in weeks 9–10 falls to +3.7% in weeks 15–16. Free delivery would need a 66% lift to pay for itself.
4. **Service quality is not the issue.** Night on-time is 80.3% vs 66.6% by day. Night AOV is lower (₹475 vs ₹575) and the refund rate higher (2.72% vs 1.81%).
5. **Cleaning changes the answer.** 30% of rows are stamped in UTC. Left unconverted, night CM looks like −₹33.33 per order, and 3,490 "night orders" appear before night delivery existed.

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
   │
   ├── src/cleaning/pipeline.py ──► data/processed/*.parquet + reports/data_quality/audit_log.csv
   │       UTC→IST · 13 city spellings → 4 · refunds split + linked · dedupe after normalisation · tests removed
   ├── sql/01_clean_orders.sql  ──► the same cleaning in DuckDB SQL (independent check)
   │
   ├── src/economics/   per-order CM + 16 stores × 56 nights grid (zero-order nights charged)
   ├── sql/02_semantic_views.sql, sql/questions/q01–q12.sql ──► zippto.duckdb
   ├── src/metrics/answers.py   SQL vs pandas reconciliation (build fails on mismatch)
   ├── src/experiments/  ITT, Welch + delta method, Holm, bootstrap, CUPED, Poisson, novelty
   ├── src/bonus/        spillover (ITT + DiD), segmentation, what-if simulator
   ├── src/forecasting/  6 models, rolling-origin backtest, 80/95% intervals
   ├── src/reporting/    figures + PDF report
   │
   ├── dashboard/app.py  Streamlit + Plotly, 11 pages, reads only dashboard/data (committed bundle)
   └── ai_assistant/     LLM text-to-SQL → sqlglot guard → read-only DuckDB sandbox; offline fallback
```

**Stack:** Python 3.11 · pandas · DuckDB · SciPy / statsmodels · Plotly · Streamlit · sqlglot · Anthropic SDK (optional) · matplotlib · ReportLab · pytest

## Run it

```bash
pip install -r requirements.txt
python src/ingestion/download_raw.py   # official dataset → data/raw/ (not committed)
python run_all.py                      # rebuilds every table, the DuckDB database, figures and the PDF (~40 s)
python -m pytest -q                    # 52 tests
streamlit run dashboard/app.py
```

The dashboard needs no raw data: it reads the committed bundle in `dashboard/data/` (14 MB). On a fresh clone, the tests that need raw data are skipped with instructions; the other 30 run.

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
| `docs/AI_JUDGMENT.md` | Where AI was used, 7 real AI errors and how each was caught |
| `docs/PRESENTATION.md`, `docs/JUDGE_QA.md` | 5-minute script, 2-minute pitch, demo order, Q&A |
| `docs/RUBRIC_MAPPING.md` | Rubric area → evidence → file → validation status |
| `reports/` | PDF report, figures, all result tables, test results |
| `notebooks/01_end_to_end_analysis.ipynb` | Executed walkthrough |

## Limitations

- Eight weeks of data; the experiment had not reached a steady state.
- Costs come only from the cost sheet. Store consolidation assumes 90% of demand is retained, and consolidation beats closing only above about 85–89% retention, so it should be piloted.
- The headline CM follows the official definition, which does not deduct refunds; refund-adjusted versions are reported alongside.
- LLM mode of the assistant is tested with a mocked model only.

Full list: section 15 of the PDF report.
