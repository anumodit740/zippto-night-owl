# Rubric mapping

Validation status: **Verified** means an executed check (a test, the reconciliation, or an executed notebook) confirms it. **Built** means it exists and was reviewed but has no automated assertion. **User action** means it needs your account.

| Area | Points | Evidence | File location | Validation status |
|---|---|---|---|---|
| **Data quality** | 12 | 9 issue types found and fixed, 20+ checks that came back clean, 37-entry audit log, every raw row accounted for, raw data immutable (SHA-256), cleaning-impact table (naive −₹33.33 vs cleaned −₹21.52), outlier and refund sensitivity, independent SQL cleaning path | `docs/DATA_AUDIT.md`, `docs/DATA_DICTIONARY.md`, `src/cleaning/pipeline.py`, `sql/01_clean_orders.sql`, `reports/data_quality/` | Verified: 11 cleaning tests; SQL = Python |
| **Unit economics** | 18 | CM per order by hour, city, store, week and arm; store-night grid of 16 × 56 with zero-order nights charged; reconciles to ₹20,60,800 exactly; waterfall; break-even (47 vs 32.7 orders); refund sensitivity; conditions for profitability | `src/economics/`, `reports/tables/econ_*.csv`, PDF section 7 | Verified: 5 economics tests, including zero-order nights and exact reconciliation |
| **Twelve questions** | 20 | Each answer has its question, exact answer, SQL, method, query output and interpretation; SQL runs from the raw table | `docs/ANSWERS.md`, `sql/questions/q01–q12.sql`, `reports/tables/answers_table.csv` | Verified: 27/27 SQL-vs-Python checks; dashboard KPIs = answers |
| **Experiment analysis** | 20 | SRM, balance with SMDs, ITT over all assigned users, Welch + delta-method CIs, effect sizes, Holm over 14 metrics, bootstrap, CUPED, regression adjustment, Poisson, sensitivity including cancelled orders, novelty (early vs late, treat × week slope), financial interpretation, break-even lift, "could it be wrong" | `src/experiments/analysis.py`, `reports/tables/experiment_*.csv/json`, PDF section 8, `docs/JUDGE_QA.md` | Verified: 3 experiment tests + denominator test; results consistent across methods |
| **Dashboard** | 12 | Streamlit + Plotly, 11 pages, 8 filters, KPI cards, drill-downs, CSV export, deep links, consistent palette, screenshots | `dashboard/app.py`, `docs/screenshots/` | Verified locally and on a fresh clone (AppTest on all pages). **User action: deploy** (`docs/DEPLOYMENT.md`) |
| **CFO memo** | 10 | One page: verdict, cause, experiment, options table, risks with confidence levels, decision requested | `docs/CFO_MEMO.md`, `reports/Zippto_Night_Owl_CFO_Memo.pdf`, page 2 of the final report | Built: numbers cross-checked against tables; renders as 1 page. **User action: public link** |
| **AI judgment** | 8 | 7 real AI errors with how each was caught, where AI was not trusted, assistant guardrails | `docs/AI_JUDGMENT.md`, PDF section 14 | Built: each error is traceable in the code and tests that fixed it |
| **Bonus** | up to 30 | (1) GenAI Ask the Data: text-to-SQL, guard, sandbox, grounding check, offline fallback; (2) 4-week forecast with intervals and backtest vs baseline (WAPE 3.04% vs 4.05%); (3) what-if simulator that reproduces the actual result; (4) spillover (ITT + DiD); (5) store-night profitability heatmap; (6) segmentation with hold-out validation; (7) executed notebook; (8) PDF report | `ai_assistant/`, `src/forecasting/`, `src/bonus/`, `notebooks/`, `reports/*.pdf` | Verified: 23 assistant tests, leakage test, what-if tests. LLM mode is tested with a mock only |

## Submission requirements

| Requirement | Status |
|---|---|
| Public GitHub repo created after 21 Dec | Repo prepared with local commits. **Not yet published**: `gh repo create zippto-night-owl --public --source . --push` |
| Commits across the 5 days | Commits so far are dated 23 Dec. **Make further commits on 24–27 Dec** (none have been backdated). |
| Live dashboard link, no login | **Not deployed yet**: Streamlit Community Cloud, main file `dashboard/app.py` |
| Public report link containing the CFO memo | The PDF is ready; the link becomes public once the repo is public |
| "What you built" (≤ 600 characters) | `docs/SUBMISSION.md` (508 characters) |
