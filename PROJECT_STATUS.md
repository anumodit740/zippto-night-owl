# PROJECT_STATUS

Last updated: 2026-12-23, end of the overnight autonomous run.

| Phase | Item | Status | Verified by |
|---|---|---|---|
| 1 | Dataset inspection, architecture, data dictionary | DONE | `docs/DATA_DICTIONARY.md` |
| 2 | Cleaning pipeline + audit log + data audit | DONE | 11 tests; row accounting asserted |
| 3 | SQL (independent raw → clean path) + 12 answers | DONE | 27/27 SQL-vs-Python checks |
| 4 | Unit economics (store-night grid, zero-order nights) | DONE | exact reconciliation to ₹20,60,800 |
| 5 | Experiment readout | DONE | tests + cross-method consistency |
| 6 | Dashboard (11 pages) | DONE locally; **not deployed** | AppTest on all pages, locally and on a fresh clone |
| 7 | Bonus: forecast, what-if, spillover, segmentation, store-night P&L | DONE | leakage test, what-if reproduces the actual result |
| 8 | Ask-the-Data assistant | DONE (offline mode fully tested; LLM mode tested with a mock only) | 23 tests |
| 9 | CFO memo + PDF report | DONE | 21-page report + 1-page memo, reviewed page by page |
| 10 | Tests, README, judge prep, rubric map, notebook | DONE | 52/52 tests pass; notebook executes with 0 errors |

## Remaining: needs your accounts (step by step in `docs/DEPLOYMENT.md`)

1. Publish the repo: `gh repo create zippto-night-owl --public --source . --push`.
2. Deploy on Streamlit Community Cloud (main file `dashboard/app.py`); optionally add the `ANTHROPIC_API_KEY` secret.
3. Make real commits on 24–27 Dec (for example, add the live links to the README).
4. Fill in the form using `docs/SUBMISSION.md`.

## Environment notes

- Windows Application Control on this machine blocks some native DLLs. `duckdb` is pinned locally to 1.1.3, and `statsmodels.api` cannot be imported, so the code imports the formula and families submodules directly.
- A repo-local git identity is set (user `sachinu25`). Your global git email is different; check it before pushing.

## Rebuild

`python run_all.py` (30 s) → `python -m pytest -q` (52 tests) → `streamlit run dashboard/app.py`
