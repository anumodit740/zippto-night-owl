# Dashboard guide

Streamlit + Plotly, `dashboard/app.py`. Run locally with `streamlit run dashboard/app.py`. Deployment: [DEPLOYMENT.md](DEPLOYMENT.md). Screenshots of every page: `docs/screenshots/`.

## Pages

| # | Page | Question it answers | Uses sidebar filters |
|---|---|---|---|
| 1 | **CFO Control Tower** | What is the decision, per city, and how sure are we? KPIs, city decision cards, break-even, scenario presets, weekly lift, forecast, evidence and confidence, risks, 30/60/90 actions | no (validated outputs) |
| 2 | Executive Overview | Headline P&L, night vs day, weekly trend, three facts behind the decision | yes |
| 3 | Night vs Day | Where night economics differ: AOV, rider cost, store cost, refunds | yes |
| 4 | City Profitability | City × period CM, per-store view | yes |
| 5 | **Profitability Intelligence** | City × hour and store × hour heatmaps, CM decomposition, cost structure and rider sensitivity, discount and refund leakage, customer value concentration | no |
| 6 | Hourly Unit Economics | CM per order and cost stack by IST hour | yes |
| 7 | Customer Behaviour & Retention | Night cohorts, repeat, frequency | yes |
| 8 | **Customer Intelligence** | Rule-based segments validated on hold-out weeks, cohort retention, k-means check, Poisson repeat test | no |
| 9 | Delivery Performance | On-time and delivery minutes by hour and city | yes |
| 10 | Experiment Analysis | ITT outcomes with CIs, novelty, randomisation checks, financial verdict, HTE, decomposition and evidence grading, integrity and contamination | no |
| 11 | What-if Simulator | Fee, free share, rider cost, demand, store cost, stores and hours per city, retention, packaging, discount, customer base; conservative/base/optimistic presets | no (hypothetical) |
| 12 | Demand Forecast | 28-night forecast with 80/95% intervals by city, backtest of 8 models, hourly top-down forecast | no |
| 13 | Data Quality | Cleaning audit, validation checks, reconciliation | no |
| 14 | **Metric Definitions** | Every KPI: definition, formula, grain, DAX equivalent, source table | no |
| 15 | Ask the Data (AI) | AI CFO Copilot: question → validated SQL → answer, with provenance | no |

Pages marked "no" read validated pipeline outputs and say so under their title. When filters remove all rows, filtered pages show an empty-state message instead of a broken chart.

## Filters (sidebar)

Since-launch toggle, city, date range, week, hour band, night/day, experiment group, store (narrowed by city), customer tenure cohort. Deep links: `?page=<page name prefix>`, e.g. `?page=experiment`.

## Labelling and conventions

- Control Tower figures are tagged **OBSERVED**, **CAUSAL**, **FORECAST** or **HYPOTHETICAL**. The simulator page carries a HYPOTHETICAL banner and shows observed values beside each output.
- Amounts in INR; ₹1 L = 1,00,000; ₹1 Cr = 1,00,00,000. Night = 00:00–03:59 IST. There are no orders between 04:00 and 05:59.
- Colour: blue = positive / primary, red = negative, grey = observed baseline; city colours are fixed per city and never re-assigned by rank.

## Downloads

Every table has a CSV download button. The sidebar has the CFO memo PDF and the final report PDF. The Control Tower exports the city recommendations.

## Reliability

- Each page renders inside an error boundary: a failure shows an error message for that page and the rest of the app keeps working.
- The sidebar shows data freshness (data window and build time from `build_info.json`) and the validation result (24/24 checks).
- `python scripts/smoke_dashboard.py` runs every page in Streamlit's AppTest and fails on any exception or error element (`--ask` also clicks every copilot suggestion). Last run: 15/15 pages OK.
- `python scripts/capture_screenshots.py <dir>` captures every page with headless Chrome, for visual review.
