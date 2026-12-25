# Business recommendations

**Decision:** end the blanket free-delivery waiver and charge ₹25 at night in every city. Keep Bengaluru's 4 night stores. Run Mumbai on 3 night stores and Gurugram and Hyderabad on 2 each, but only after a pilot shows that night demand follows the remaining stores.

All P&L figures for the plan are **HYPOTHETICAL** (what-if simulator, 8 weeks of night contribution margin after store cost). Observed figures are labelled. Sources: `reports/tables/city_recommendations.csv`, `whatif_presets.csv`, `whatif_scenarios.csv`.

## Where we are (OBSERVED, 28 Sep – 22 Nov 2026)

- Night CM: **−₹6.32 L** over 8 weeks, **−₹21.52 per night order**. Day orders earn +₹97.17 each, but the cost sheet gives day operations no fixed cost, so the day figure is incremental margin, not a fully loaded profit.
- A night order earns ₹48.71 before store cost. The ₹2,300 store-night needs **47.2 orders** to break even at today's fee mix, or **37.1** if everyone pays ₹25. Stores average 32.7. **15 of 16 night stores lose money.** With everyone paying, 8 would still be below break-even.
- Free delivery raised night orders by 14.85% (CAUSAL), but the lift fell from 32% to 3.7% within 8 weeks, and it cut night margin per user by 31%.

## The plan and its range

| Case | Assumptions | 8-week night CM |
|---|---|---|
| Observed | as recorded | −₹6.32 L |
| Conservative | 80% of demand follows consolidation, rider cost +10%, demand −5%, 5% of customers lost | **−₹2.08 L** |
| **Base** | 90% of demand follows consolidation, costs as observed | **+₹1.70 L** |
| Optimistic | all demand follows, rider cost −5%, demand +5% | +₹4.48 L |

In the conservative case the plan still beats today by ₹4.24 L, but it loses money, and closing nights entirely (₹0) would be better. That is why every consolidation is a pilot with a kill rule.

## Per city

| City | Decision | Confidence | Night stores | Base case | Pilot pays only if |
|---|---|---|---|---|---|
| Bengaluru | **Maintain** | Medium | 4 | +₹83,232 | (no consolidation) orders per store-night stay ≥ 37 after the fee change |
| Mumbai | **Optimize** | Medium | 3 | +₹69,914 | ≥ 76% of night demand follows the remaining stores |
| Gurugram | **Optimize** | Low | 2 | +₹3,186 | ≥ 89% of night demand follows |
| Hyderabad | **Optimize** | Low | 2 | +₹14,098 | ≥ 85% of night demand follows |

Rules (`src/decision/recommendations.py`): *Expand* = profitable with 4 paid stores in both base and conservative cases and utilisation ≥ 110% of paid break-even; *Maintain* = profitable in the base case with 4 stores; *Optimize* = the smallest consolidation that is profitable in the base case; *Restrict* = nothing is profitable. Confidence is Low when the retention needed is within 5 percentage points of the assumed 90%. No city qualifies for Expand.

Mumbai with 4 paid stores is −₹8,184 in the base case, so it is not quite a "Maintain".

## What not to do

- **Do not extend free delivery** to drive habit. The lift is novelty (CAUSAL weekly decline; repeat rate explained by frequency alone, Poisson p = 0.80).
- **Do not target free delivery at a subgroup.** No dimension shows a different effect after multiple-testing correction.
- **Do not plan on fees above ₹25 from this data.** Only ₹0 vs ₹25 was tested; the simulator extrapolates linearly above ₹25.
- **Do not shorten hours as the first lever.** Scenario E (close Hyderabad and Gurugram at 03:00) assumes store cost falls pro rata with hours, which the cost sheet does not say.

---

# WHAT WE WOULD DO NEXT AT ZIPPTO

## 30 days: stop the bleeding, keep measuring

- End the blanket waiver: ₹25 night fee everywhere. Keep a **10% holdout on free delivery** for 4 weeks, to measure the steady-state fee response directly instead of from weeks 15–16.
- Put the weekly scorecard live: orders per store-night vs the paid break-even (≈ 37), night CM per order, on-time %, weekly lift in the holdout.
- Re-run `python run_all.py` weekly on the new data. Forecast for the next 28 nights: 14,154 night orders (95% interval in the dashboard), so a sharp drop below the interval is an early warning.
- Agree kill rules with city ops before any pilot (below).

## 60 days: pilot the network change

- **Priority by money vs order by risk.** Hyderabad and Gurugram lose the most (84% of the night loss), so they matter most. The pilots are ordered by risk instead.
- **Mumbai: 4 → 3 night stores; Hyderabad: 4 → 2.** Start with these: Mumbai has the widest margin (needs 76%), and Hyderabad tests the deep cut with a slightly lower bar (85%) than Gurugram.
- Measure **demand retention** (night orders in the consolidated area vs the pre-pilot run rate, adjusted by the forecast), delivery minutes and on-time against the 15-minute promise, and cancellations.
- **Kill rule:** if retention stays below the city's break-even (76% / 85%) for 2 consecutive weeks, or night on-time falls below 70%, revert. For Hyderabad, the fallback is closing nights (scenario F logic), not reopening 4 stores.
- Gurugram follows only if Hyderabad clears its bar: it needs 89%.

## 90 days: scale what worked, test the next lever

- Roll out the consolidations that cleared their retention bar.
- Run a **randomised fee test (₹25 vs ₹35)** in one city, to replace the simulator's extrapolation with evidence.
- Ask finance for **day-side fixed costs**, so night and day can be compared fully loaded.
- Model store capacity and delivery distance, the two gaps in the current simulator, before any further cut.
- Re-forecast with the new network and refresh the board pack from the same pipeline.

## What would change the recommendation

| If we learn | Then |
|---|---|
| Retention after consolidation < break-even | close nights in that city instead (₹0 beats a loss) |
| Steady-state fee response much weaker than −3.7% | Bengaluru and Mumbai may support 4 stores; re-run the simulator |
| Day operations carry real fixed costs | revisit the night vs day comparison, not the night decision |
| Night orders keep falling ≈ 1–2% a week (the current trend) | break-even gets harder; bring the Gurugram decision forward |
