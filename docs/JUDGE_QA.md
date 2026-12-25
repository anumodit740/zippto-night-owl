# Judge Q&A preparation

Every answer below is backed by a file in this repo; the file is named in brackets.

## The three walkthrough questions

### 1. "Walk us through one cleaning decision."
**UTC vs IST timestamps.**
- **What we saw:** `created_at` comes in two formats. 102,224 rows end in `Z` (ISO UTC); the rest are naive local time.
- **Evidence it's UTC:** the `Z` rows are exactly the `legacy_pos` rows (0 exceptions). The decisive test: after adding 5:30, the number of night orders *before* night delivery launched is exactly 0. Without the conversion there are 3,490, which is impossible.
- **Why it matters:** night is defined in IST. Unconverted, 17,710 orders switch between night and day, and night CM looks like −₹33.33 instead of −₹21.52.
- **Knock-on decision:** duplicates are detected *after* conversion. 2,569 of the 3,702 duplicates are the same order re-sent with a UTC timestamp or a different city spelling, so a `DISTINCT *` would keep them.
[docs/DATA_AUDIT.md, reports/tables/cleaning_impact.csv, src/cleaning/pipeline.py `parse_timestamps`]

### 2. "How did you compute margin?"
- **Per order:** CM = 0.22 × (GMV − discount) + delivery fee − rider cost for that IST hour (₹58 at 00–03, ₹42 at 04/05/22/23, ₹34 otherwise) − ₹7 packaging − store-cost share.
- **Store-cost share:** build a grid of every night-enabled store (16) × every night since launch (56) = 896 store-nights, each costing ₹2,300. Divide each store-night's cost equally across its delivered night orders. A store-night with zero orders still costs ₹2,300; it goes to an "unabsorbed" line that is included in all totals. (There were 0 such nights, but a test enforces the logic.)
- **Reconciliation:** allocated + unabsorbed = 16 × 56 × 2,300 = ₹20,60,800 exactly.
- **Night total:** variable CM ₹14,29,287 − ₹20,60,800 = −₹6,31,513 → −₹21.52 per order.
- **Refunds:** the official definition doesn't deduct them, so the headline doesn't. As a sensitivity check, reversing the margin on refunded orders gives −₹24.36, and a full write-off gives −₹34.44.
[src/economics/unit_economics.py, tests/test_economics.py]

### 3. "Could your experiment result be wrong?"
Things we checked:
1. **Randomisation:** 21,098 vs 20,902; SRM χ² p = 0.34. Balance on pre-launch orders, GMV, CM and city is fine. Pre-period activity and tenure differ statistically (p = 0.002 / 0.009), but the standardised differences are ≤ 0.031. Regression adjustment for them moves the lift from 14.85% to 14.92%.
2. **Denominator:** we divide by all 42,000 *assigned* users (LEFT JOIN, zeros included). Dividing by orderers would condition on a post-treatment outcome.
3. **Chance:** p ≈ 2×10⁻¹⁰. Bootstrap CI 10.2–19.7%; Poisson rate ratio 1.149; including cancelled orders, 15.2%.
4. **Arm labels:** the fee policy matches the arms on 100% of night orders (₹0 free, ₹25 control).
5. **Multiple testing:** Holm across 14 metrics. The primary survives; total orders, repeat and night revenue survive; conversion does not.

**What *is* fragile: duration.** The 14.85% is an 8-week average of a decaying effect: 32% in weeks 9–10, 3.7% in weeks 15–16, with the weekly CI including 0 by week 16. Promising "+15% forever" would be wrong; plan with about 4%. Longer-run effects (habit, churn, day orders) are not measurable in 8 weeks.
[src/experiments/analysis.py, reports/tables/experiment_summary.json]

## Technical questions

- **Why Welch, not a plain t-test?** The variances differ between arms (count data). Welch is robust to that and, with n ≈ 21,000 per arm, the CLT makes the mean comparison valid. A test checks it against scipy.
- **How do you get a CI on a relative lift?** Delta method on the ratio of means, checked against a 2,000-draw bootstrap (they agree to within 0.2 pp).
- **Why not CUPED for the primary metric?** Pre-period night orders are 0 for everyone (night didn't exist yet), so there is no pre-period covariate for night. CUPED is applied to total orders (θ = 0.64), and regression adjustment uses pre-period day behaviour.
- **What's the novelty test?** An OLS model of weekly night orders per user on treat × week, with user-clustered SEs. The slope is −0.0034 orders per week (p ≈ 5×10⁻¹⁴); the control trend is flat (p = 0.12). Separately, the early-vs-late lift difference is 28.2 pp (CI 21.1–36.1).
- **How do you prevent forecast leakage?** Rolling origins (days 28/35/42/49), and each model sees only data before its origin. A unit test corrupts all future values and asserts that the forecasts don't change. The model is chosen by backtest WAPE: SES at 3.04% vs the seasonal-naive baseline at 4.05%.
- **How is the SQL validated?** It is an independent implementation from the *raw* table (sql/01_clean_orders.sql: parse, dedupe with `row_number()`, refunds, store-night grid with `generate_series`). The build fails if any of the 27 checks differs from pandas.
- **How do you stop the AI assistant from doing damage?**
  - sqlglot parses the SQL: a single SELECT only, whitelisted tables, no file, settings or system functions, LIMIT added, 15-second timeout.
  - DuckDB runs in-memory with `enable_external_access=false` and the configuration locked, so `read_csv` fails even if the guard is bypassed.
  - The SQL is always shown, and numbers in the explanation are checked against the result table.
  - Every column is checked against the schema, so invented columns are rejected; raw customer and order ids cannot be selected.
  - A policy layer refuses injection, personal-data and unanswerable questions before any SQL, and asks for clarification on vague ones.
  - Offline mode when no key is set. Evaluation on every build: 41/41 questions, 20/20 attacks, 5/5 sandbox escapes. [reports/ai_eval_report.md]
- **Do the Power BI numbers match?** No PBIX exists (Power BI Desktop was not available). The star schema and every DAX measure are emulated in pandas and checked against the SQL answers, an independent DuckDB query, the simulator and a synthetic zero-order store-night: 71/71. [powerbi/validation_report.md]
- **Are the forecast intervals calibrated?** On the backtest, the total's 95% interval covered 94.3% of nights and the 80% interval 85.7%.
- **What about the dashboard numbers?** They are computed by the same metric engine (`src/metrics/core.py`), and a test asserts the dashboard KPIs equal the validated answers.

## Business questions

- **"Why not just raise the night fee?"** Each ₹1 of fee is worth about ₹1 of CM per order, but the store cost is ₹70 per order. Even everyone paying ₹25 leaves −₹3.6 lakh per 8 weeks. Utilisation (orders per store-night) is the lever; the fee alone isn't enough.
- **"Why not close nights entirely?"** That gives ₹0. The recommended plan gives +₹1.70 lakh per 8 weeks in the base case: Bengaluru alone earns +₹83,232 with everyone paying. But in the conservative case the plan loses ₹2.08 lakh, so closing would be better. That is why every consolidation is a pilot with a kill rule, and why "close nights in that city" is the fallback. (We do not use the paid arm's +₹10.58 / +₹4.31 per order for this. That arm's store cost is shared with the free arm's orders, so it overstates an all-pay world: Mumbai with 4 paid stores is −₹8,184 when simulated.)
- **"Does night bring customers who also order by day?"** We find no evidence. Free delivery's day-order effect is +0.95% (p = 0.28), and adopters vs matched non-adopters DiD is n.s.
- **"Is the 86% repeat rate proof of loyalty?"** No. Order counts fit a Poisson distribution (λ ≈ 3.1), and an 86% repeat rate is what that frequency produces. Segments built on weeks 9–14 have the same hold-out activity (about 53%).
- **"What's the risk in your recommendation?"** The consolidation assumes 90% of demand follows the remaining stores, which was never observed. Each consolidation pays only above 76% (Mumbai), 85% (Hyderabad) or 89% (Gurugram) retention. Hence pilots in Mumbai and Hyderabad first, with a kill rule; Gurugram follows only if Hyderabad clears its bar. Range: −₹2.08 lakh to +₹4.48 lakh. [docs/BUSINESS_RECOMMENDATIONS.md]
- **"Why is Mumbai 'Optimize' if it is nearly break-even?"** With everyone paying ₹25 and 4 stores it still loses ₹8,184 per 8 weeks (modelled). With 3 stores it makes +₹69,914 if at least 76% of demand follows. The rules are in `src/decision/recommendations.py`.
- **"Does free delivery work better for some customers?"** New-to-ordering customers show a larger lift (Cochran's Q p = 0.027), but not after Holm across the three dimensions tested (p = 0.080). We treat it as exploratory and do not recommend targeting. [docs/EXPERIMENT_METHODOLOGY.md §5]
- **"What would change your mind?"** Evidence that night customers are more valuable over time (lifetime value or day spillover over more weeks), or a pilot showing that store consolidation loses more than 15% of demand.

## Hard cross-examination

- **"Your night CM includes a store cost; isn't that partly fixed anyway?"** The cost sheet defines it as a night-specific cost per store-night, which we follow. If part of it were sunk, nights would look better. We report variable CM (₹48.71 per order, positive) separately so the CFO can see both views.
- **"Hours 04:00–05:59 have no orders. Is that a data gap?"** The data has no orders at 04:00–05:59 in any of the 16 weeks, before or after launch, so it reads as a closed window between night and day service, not a gap. We report it rather than assume more.
- **"How did you handle refunds of orders placed before launch?"** Refunds are attributed to the parent order's timestamp, so a refund on 28 Sep of a 27 Sep order stays pre-launch.
- **"Why keep GMV outliers?"** The tail is smooth up to ₹4,088, which is plausible for grocery baskets. Excluding them changes night CM from −₹21.52 to −₹21.94: no conclusion changes.
- **"The pre-period imbalance is significant. Isn't the randomisation broken?"** With 21,000 per arm, tiny differences become 'significant'. The standardised differences are ≤ 0.031, and adjusting for them changes nothing.
- **"Where did AI get it wrong?"** 16 real cases are in docs/AI_JUDGMENT.md. Two good examples: a double-rounded Q12 answer (14.86% vs the true 14.85%), caught by the SQL-vs-Python reconciliation; and a recommendation to keep Mumbai's 4 stores, based on the paid arm's CM per order, which the city-by-city simulation overturned (−₹8,184).
- **"Isn't day CM of ₹97 unfair to nights?"** Yes, partly: the cost sheet gives day operations no fixed cost, so day CM is incremental. The night decision does not depend on the comparison: nights lose money on their own costs.
