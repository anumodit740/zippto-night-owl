# Final readiness report

Date: 25 Dec 2026. Deadline: Sun 27 Dec 2026, 11:59 PM IST.

**Verdict: the build is ready to submit.** What remains needs the user's accounts: publish the repo, deploy the dashboard, make commits on the remaining days, and submit the form. Nothing below is reported as passed unless it was executed.

## 1. What was verified (executed on 25 Dec 2026)

| Gate | Command | Result |
|---|---|---|
| Pipeline from scratch | delete `data/processed/*`, then `python run_all.py` | 23/23 steps OK, 79 s, peak memory about 1.06 GB; every table in `reports/tables/` reproduced byte for byte |
| Unit and integration tests | `python -m pytest -v` | **82 passed**, 0 failed, 0 skipped (`reports/test_report.txt`, `reports/test_results.xml`) |
| SQL vs Python | inside `run_all.py` step 4 | 27/27 checks match |
| Data validation | `src/validation/checks.py` | 24/24 checks pass |
| Power BI measures | `powerbi/validate_measures.py` | 71/71 PASS (emulated DAX vs answers, DuckDB on the star schema, simulator, zero-order store-night) |
| AI copilot | `python -m ai_assistant.eval_suite` | 41/41 questions; 20/20 SQL attacks blocked; 5/5 sandbox escapes blocked |
| Dashboard | `python scripts/smoke_dashboard.py --ask` | 15/15 pages render without exceptions; all 9 copilot suggestions answered |
| Visual review | `python scripts/capture_screenshots.py` | 15 screenshots reviewed by eye; issues found were fixed before the final capture |
| Scenarios | `tests/test_whatif.py`, `tests/test_upgrade.py` | the simulator reproduces the observed P&L exactly; presets = recommendations |
| Forecast backtest | `tests/test_forecast.py`, `tests/test_upgrade.py` | no leakage; SES WAPE 3.04% vs seasonal-naive 4.05%; 95% interval coverage 94.3% |
| Fresh clone | `python scripts/verify_fresh_clone.py` | no raw data, `.env`, key patterns or local paths tracked; 56 passed and 26 skipped (need raw data); 15/15 pages; AI gate OK |
| Notebook | nbclient re-execution | 0 cell errors |
| Report | ReportLab build, pages rendered | 23-page report; CFO memo = 1 page |

## 2. Features added and improved

See `UPGRADE_CHANGELOG.md`. In short: CFO Control Tower and 3 more dashboard pages; profitability intelligence; advanced experiment science (HTE, contamination, evidence grading); 8-model forecast with hourly split; simulator presets; recommendation engine; validated customer segments; guarded AI CFO Copilot with an evaluation suite; Power BI star schema, DAX and themes; validation framework; reliability tooling; 8 new documents.

## 3. Known limitations (not hidden)

| Limitation | Effect | Where disclosed |
|---|---|---|
| **No `.pbix` file.** Power BI Desktop is not installed here, and an empty or unverified PBIX would be misleading. | The Power BI layer is a validated specification plus data, not a built report. DAX is checked by emulation, not in the Power BI engine. | `powerbi/README.md` |
| **LLM mode not run live.** No API key was used, to avoid paid calls. | The live LLM path is covered by mocked tests; offline mode is fully evaluated. | `docs/AI_JUDGMENT.md`, `reports/ai_eval_report.md` |
| **Not deployed; repo not published.** | No live link exists yet. | `docs/DEPLOYMENT.md` |
| **Demand retention after consolidation is unobserved.** | The plan's range is −₹2.08 L to +₹4.48 L; Gurugram and Hyderabad have Low confidence. | memo, `docs/BUSINESS_RECOMMENDATIONS.md` |
| **Only ₹0 vs ₹25 was randomised.** | Fees above ₹25 are extrapolated. | simulator banner, copilot warnings |
| **Day operations carry no fixed cost in the cost sheet.** | Day CM is incremental. | memo, report, Control Tower |
| **8 weeks of data.** | No seasonality; persistence of effects after week 16 is unknown. | report §15 |
| **Fresh-clone check reuses this Python environment.** | Dependency resolution on Streamlit Cloud's Linux image is not tested. | `reports/TEST_REPORT.md` |
| **Committed dashboard bundle.** `dashboard/data/` holds derived, cleaned order rows with pseudonymous customer and store ids (no names or contact details), needed for the dashboard to run without raw data. The raw competition files are not committed. | If the competition rules forbid redistributing derived rows, remove `orders.parquet` and related files before publishing, and the dashboard would need the raw data. | this report, `.gitignore` |

## 4. Deployment requirements

- Python 3.11; `pip install -r requirements.txt` (exact pins).
- Streamlit Community Cloud: repo `zippto-night-owl`, branch `main`, main file `dashboard/app.py`, Python 3.11. No secrets needed; `ANTHROPIC_API_KEY` is optional for LLM mode.
- After deploying, open the URL in a private window and click through the pages.

## 5. Security and data checks

- No API keys or credentials in the repo; `.env` is git-ignored, and `.env.example` documents the variables.
- Raw competition files and the DuckDB database are git-ignored (`git ls-files | grep -E "data/raw/.*\.csv|\.env$|\.duckdb$"` prints nothing).
- Test logs have local paths and the hostname redacted.
- The copilot cannot read files, reach the network, change settings or return raw customer or order ids.

## 6. Rubric mapping

`docs/RUBRIC_MAPPING.md`: each area → evidence → file → validation status.

## 7. Next steps

**For the user, before the deadline:**
1. Check the dashboard bundle decision in section 3, then `gh repo create zippto-night-owl --public --source . --push`.
2. Deploy on Streamlit Cloud and confirm it opens logged-out.
3. Add the live links to the README and commit on 26 and 27 Dec (real dates, nothing backdated).
4. Optional: build the PBIX in Power BI Desktop from `powerbi/` and compare its cards with the 10 values in `powerbi/README.md`.
5. Submit the form with `docs/SUBMISSION.md` (481 characters).

**For Zippto:** `docs/BUSINESS_RECOMMENDATIONS.md` → "WHAT WE WOULD DO NEXT AT ZIPPTO" (30/60/90 days).
