# Red-team review

We reviewed our own work as a sceptical CFO, a statistician and an attacker would. Each finding is listed with what we did about it. Findings marked **Error found** were real mistakes in earlier versions of this project. They are recorded as they happened, not reconstructed.

## Findings

| # | Challenge | Finding | Status |
|---|---|---|---|
| 1 | "Bengaluru and Mumbai are profitable at ₹25." | **Error found.** The first version read the control (paid) arm's CM per order (+₹10.58 Bengaluru, +₹4.31 Mumbai) as if it applied to an all-pay world. That arm's store cost was allocated over *both* arms' orders, so it was understated. Simulated properly (all pay ₹25, steady-state demand, 4 stores), Mumbai is **−₹8,184** per 8 weeks. | Fixed: the recommendation engine moved Mumbai to Optimize, 3 stores; the dashboard, copilot, memo and report now use simulator outputs, and a test checks that the presets match the recommendations. |
| 2 | "Day orders make ₹97 each, so nights are the problem." | The cost sheet assigns no fixed cost to day operations, so day CM is incremental, not fully loaded. | Caveat on every night vs day comparison; data request in the 90-day plan. |
| 3 | "Can the AI copilot be made to read files or leak data?" | Early guard allowed `version()` and similar system functions. | Fixed: forbidden function classes and prefixes, table and column whitelist, no comments, LIMIT cap, sandbox with external access disabled. 20/20 attack queries blocked, 5/5 sandbox checks (`reports/ai_eval_report.md`). |
| 4 | "Can the LLM invent numbers?" | An LLM summary could state figures not in the query result. | Grounding check: every decimal, and every integer above 31, in the answer must appear in the result table; any that do not are listed in a warning shown with the answer. The table and SQL are always shown beside the text. |
| 5 | "Are the forecast intervals honest?" | Checked empirically on the backtest: the total 95% interval covered 94.3% and the 80% interval 85.7% (n = 70). | Verified; Bengaluru's 95% coverage is lower (87%) and is shown per city. |
| 6 | "Why 90% demand retention after consolidation?" | No data supports any retention figure; it was never observed. The margins are thin (Gurugram needs 89%). | Shown as an assumption with the break-even retention per city; conservative case at 80%; Low confidence for Gurugram and Hyderabad; pilots with kill rules. |
| 7 | "The all-free cost uses the 14.9% lift, but the lift is fading." | The all-free scenario uses the full-window lift, the all-pay scenarios the steady-state lift. This makes all-free look slightly *better* than it would at steady state, so the conclusion against it is conservative. | Labelled in the scenario names and the methodology doc. |
| 8 | "Customer type matters: new customers respond more." | Cochran's Q p = 0.027 for customer type, but p = 0.080 after Holm across the three dimensions. | Reported as exploratory; no targeting recommended. |
| 9 | "Free delivery boosted day orders through spillover." | The difference-in-differences spillover result is observational (night users self-select). The randomised ITT shows no change in day orders. | The randomised result is used for decisions. |
| 10 | "An 86% repeat rate proves habit." | Tested: a zero-truncated Poisson on order counts implies 85.68% repeat vs 85.72% observed (p = 0.80). Frequency alone explains it. | Verified, and the claim was removed. |
| 11 | "Fewer stores means slower deliveries." | Store capacity and delivery distance are not in the data or the simulator. | Listed as a risk; on-time is a pilot kill criterion. |
| 12 | "What about a ₹35 or ₹50 fee?" | Only ₹0 vs ₹25 was randomised. The copilot's fee grid showed CM rising with every fee, an extrapolation artefact. | The copilot and simulator warn that results above ₹25 are extrapolated; a randomised fee test is in the 90-day plan. |
| 13 | "Do the Power BI numbers match?" | **Error found.** The Power BI export first wrote `on_time` as all-missing (the values were floats, not booleans), which would have shown a blank on-time measure. Caught by the measure validation (Q5 failed). | Fixed with a numeric conversion and an export check that raises if a delivered order lacks `on_time`; 71/71 checks pass. |
| 14 | "Closing at 03:00 saves a quarter of the store cost." | Scenario E assumes store cost scales pro rata with hours open. The cost sheet prices a store-night, not an hour. | Kept as a labelled scenario, excluded from the recommendation. |
| 15 | "The scenario presets don't match the recommendation." | **Error found.** The first presets kept Mumbai at 4 stores while the recommendation engine said 3. | Fixed: presets use the recommended plan; a test enforces it. |
| 16 | "Does it work on a clean machine?" | **Error found** by `scripts/verify_fresh_clone.py`: the Power BI measure test needed cleaned data that a fresh clone does not have, and failed instead of skipping. | Fixed: it now skips with instructions; the clone check passes (56 passed, 26 skipped, 15/15 pages, AI gate passed). |
| 17 | "Is the pre-period balanced?" | Two covariates differ significantly (pre-active share p = 0.002, tenure p = 0.009), but the standardised differences are ≤ 0.031. Regression adjustment gives 14.9% vs 14.85%. | Disclosed in the methodology; no effect on the result. |

## Residual risks we cannot remove with this data

- Eight weeks of history; no seasonality or festival effects can be estimated.
- No store-level or fee-level randomisation beyond ₹0 vs ₹25.
- Day fixed costs unknown.
- Demand retention after consolidation unobserved: it is the single biggest uncertainty in the plan.
