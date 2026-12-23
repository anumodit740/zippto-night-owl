# Test report

**Result: 52 passed, 0 failed, 0 skipped**, executed with `python -m pytest -v` on 23 Dec 2026, after a full `python run_all.py` rebuild from raw data. The raw log is in `reports/test_report.txt` and JUnit XML in `reports/test_results.xml`.

**Fresh-clone check:** `git clone` into an empty folder with no raw or processed data gave 30 passed and 22 skipped. The skipped tests need the raw data, and the skip message says how to get it. The dashboard smoke test passed on all 11 pages, the city and night filters, and the AI assistant button. This is the setup Streamlit Cloud will see.

## Coverage of the required QA areas

| Required check | Test(s) | What is asserted |
|---|---|---|
| Duplicate handling | `test_cleaning::test_duplicates` | 3,702 removed (3,579 orders + 123 refunds); order_id unique after cleaning; equals raw rows − distinct ids |
| Timestamp conversion | `test_utc_converted_to_ist_with_date_rollover`, `test_utc_row_count` | `Z` → +5:30 with date rollover; 102,224 UTC rows = exactly the legacy_pos rows |
| Midnight boundary | `test_midnight_window_boundaries` | 00:00:00 and 03:59:59 are night; 04:00:00 and 23:59:59 are day; the same holds for UTC inputs either side (18:29:59Z / 18:30:00Z / 22:29:59Z / 22:30:00Z); the cleaned flag equals hour < 4 |
| Launch boundary | `test_launch_boundary` | since-launch flag equals IST ≥ 2026-09-28 00:00; no night order before launch |
| Refunds | `test_refunds_linked_and_attributed_to_parent`, `test_refund_rate_uses_parent_classification` | every refund has a delivered parent; refund ≤ parent GMV; refund rows are parent + 6h; Q9 uses the parent's period |
| Discounts | `test_discount_not_double_counted_and_refund_excluded`, `test_order_formula_by_hand` | net revenue = 0.22 × (GMV − discount) + fee on every row; a hand-computed discounted night order matches |
| Store-night allocation | `test_store_cost_reconciles_exactly`, `test_zero_order_store_nights_are_charged` | 896 store-nights; allocated + unabsorbed = ₹20,60,800 exactly; every store-night's orders sum to ₹2,300; a toy store with zero orders is still charged 56 × ₹2,300 |
| Contribution margin | `test_order_formula_by_hand`, `test_q6_matches_economics` | CM formula by hand; Q6 equals the economics engine |
| Repeat rate | `test_repeat_rate_definition` | customers with ≥ 2 delivered night orders since launch / night customers |
| Experiment denominator | `test_experiment_denominator_includes_zero_order_users`, `test_readout_consistent_with_q12` | 42,000 assigned users (21,098 free); readout lift = Q12; SRM p > 0.01; lift inside bootstrap CI |
| Statistics | `test_compare_means_matches_scipy_welch`, `test_holm_monotone` | our Welch p equals scipy's; Holm-adjusted ≥ raw and ≤ 1 |
| Forecast leakage | `test_forecast::test_no_future_leakage`, `test_backtest_horizon` | corrupting all values after day 30 leaves the day-28-origin forecasts unchanged, for all 6 models |
| Dashboard reconciliation | `test_dashboard_matches_answers`, `test_filters_partition` | dashboard KPIs (orders, night share, repeat, CM, AOV, on-time, refund rate, per-city CM and net GMV) equal the validated answers; city filters partition the total |
| SQL vs Python | `test_sql_and_pandas_agree_on_every_answer` | all 27 checks match (SQL path starts from the raw table) |
| Raw data immutability | `test_raw_files_unchanged`, `test_dashboard_cost_copies_identical_to_raw` | SHA-256 manifest matches; the bundled cost files are byte-identical to the raw ones |
| Row accounting | `test_every_raw_row_accounted_for` | clean + refunds + excluded = 340,249, with no id appearing twice |
| AI SQL guard | `test_guard_blocks` ×17, `test_guard_allows_and_limits` | DROP/DELETE/UPDATE/INSERT/COPY/ATTACH/PRAGMA/SET/INSTALL, read_csv/read_parquet/file paths, getenv, information_schema, unknown tables and multi-statement inputs are all blocked; valid SELECTs pass with LIMIT 1000 |
| AI sandbox | `test_sandbox_blocks_files_even_without_guard` | the DuckDB engine itself refuses file reads and settings changes |
| AI answers | `test_offline_answers_match_validated_numbers`, `test_llm_path_with_mock`, `test_llm_malicious_sql_refused`, `test_grounding_check_flags_invented_numbers` | offline answers equal Q7/Q8/Q12; what-if answers are labelled HYPOTHETICAL; off-topic questions are refused rather than answered; mocked LLM SQL runs; malicious LLM SQL is refused; invented numbers are flagged |
| What-if | `test_baseline_reproduces_observed`, `test_closing_everything_costs_nothing` | default scenario = 29,343 orders and −₹6,31,513 |

## Other validation runs (not pytest)

| Check | Result |
|---|---|
| Streamlit AppTest: 11 pages + filters + Ask button (local and fresh clone) | all OK, no exceptions |
| Executed notebook `notebooks/01_end_to_end_analysis.ipynb` | 0 cell errors; prints "raw files unchanged: True", "27 / 27" |
| Screenshots of all 11 pages (headless Chrome) | captured and reviewed by eye: `docs/screenshots/` |
| PDF report rendered page by page | 21 pages reviewed for layout; CFO memo PDF = 1 page |

## Not tested

- LLM mode of Ask the Data against the live Anthropic API: no key was used in this build. It is covered by mocked tests only.
- The deployed Streamlit Cloud app: it is not deployed yet (see `docs/DEPLOYMENT.md`).
