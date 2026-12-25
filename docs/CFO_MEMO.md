# MEMO: Zippto Night Owl, eight weeks in

**To:** CFO  **From:** Analytics  **Re:** Are late-night orders making or losing money?  **Data:** 28 Sep – 22 Nov 2026 (56 nights), 316,981 cleaned delivered orders

## Bottom line

**Night delivery is losing money: −₹6.32 lakh in 8 weeks (−₹21.52 per order).** Day orders earn +₹97.17 each. Free night delivery made the loss worse, and the extra demand it bought is fading.

**Recommendation:**
1. End free night delivery and charge everyone ₹25.
2. Keep Bengaluru's 4 night stores.
3. Consolidate where volume is thin: Mumbai to 3 night stores, Hyderabad and Gurugram to 2 each. Pilot first.

Modelled result (hypothetical): **+₹1.70 lakh per 8 weeks instead of −₹6.32 lakh.** The range is −₹2.08 lakh (conservative) to +₹4.48 lakh (optimistic). It depends on how much night demand follows the remaining stores.

## Why nights lose money

- **The store cost is the problem, not the basket.** Each night order makes ₹48.71 before store cost: ₹102 goods margin + ₹12 fee − ₹58 rider − ₹7 packaging. The fixed ₹2,300 per store per night then costs ₹70.23 per order. Break-even is **47 orders per store-night**; stores average **32.7**. 15 of 16 night stores lose money.
- **Hyderabad (−₹52.14/order) and Gurugram (−₹50.65) carry 84% of the loss.** They do about 23 orders per store-night against a break-even of 47. Bengaluru (−₹1.77) and Mumbai (−₹9.41) are close to break-even. If everyone paid ₹25, Bengaluru would be profitable with 4 stores (+₹83,232 per 8 weeks), but Mumbai would still lose ₹8,184, so it needs one store fewer.
- **Night baskets are smaller** (AOV ₹475 vs ₹575 by day), and riders cost ₹58 vs ₹34.
- **Day margin is incremental.** The cost sheet gives day operations no fixed cost, so +₹97.17 is not a fully loaded day profit.
- **Service is not the issue.** On-time is 80.3% at night vs 66.6% by day, under a looser 15-minute promise. The night refund rate is higher: 2.72% of GMV vs 1.81%.

## The free-delivery experiment: real lift, wrong economics

- **Randomisation is clean.** 42,000 users split 21,098 / 20,902 (sample-ratio p = 0.34), and pre-period behaviour is balanced (all standardised differences < 0.031).
- **Free delivery raised night orders per assigned user by +14.85%** (95% CI +10.0% to +19.7%, p ≈ 2×10⁻¹⁰). The result holds under bootstrap, Poisson and regression-adjusted analyses. It did *not* raise day orders (+0.95%, n.s.) or the share of users who ever order at night (+1.7%, n.s.).
- **The lift is a novelty effect.** It was +32% in weeks 9–10 and +3.7% in weeks 15–16; the decline is significant (p < 10⁻¹³).
- **It costs more than it brings.** Night variable margin per user is **−31%**, because each free order gives up the ₹25 fee and earns ₹37 instead of ₹62. Free delivery would pay for itself only with a **66% lift**; we got 15%, falling towards 4%.
- **At full scale** (each arm's results scaled to all users): all-free nights would lose ₹8.9 lakh per 8 weeks, against ₹3.7 lakh if everyone paid, ₹5.2 lakh worse. The simulator below gives similar figures.

## Options (8-week night contribution margin, modelled with the what-if simulator)

| Option | Night CM, 8 weeks |
|---|---|
| Today (50% free) | −₹6.32 lakh |
| All pay ₹25 | −₹3.64 lakh |
| All free | −₹8.96 lakh |
| All pay ₹25 + Hyderabad and Gurugram on 2 night stores each | +₹0.92 lakh |
| **Recommended: all pay ₹25 + Mumbai on 3, Hyderabad and Gurugram on 2 night stores** | **+₹1.70 lakh** (conservative −₹2.08 L, optimistic +₹4.48 L) |
| All pay ₹25, close Hyderabad and Gurugram nights | +₹0.75 lakh |
| Close all nights | ₹0 |

All options except "Today" are hypothetical; the base case assumes 90% of night demand follows a consolidation.

## Risks, and how confident we are

- **High confidence:** the loss and its cause. The answers reconcile exactly between SQL and Python and with the cost sheet to the rupee.
- **Medium to low confidence:** the consolidation savings. They assume 90% of night demand follows the remaining stores. Each consolidation pays only above a city-specific retention: Mumbai 76% (Medium confidence), Hyderabad 85% and Gurugram 89% (Low). In the conservative case the plan still loses ₹2.08 lakh, and closing nights would be better. So pilot Mumbai and Hyderabad first, with a kill rule: revert, or close nights in that city, if retention stays below its break-even for 2 weeks.
- **Not measured:** long-term loyalty or brand effects of nights, and effects on day orders over a longer period (none seen so far).
- Eight weeks of data: re-check after 4 more weeks. The forecast is about 505 night orders per night, flat.

**Decision requested:** end free night delivery from next week (10% holdout to measure the fee response), and run 4-week consolidation pilots in Mumbai (3 stores) and Hyderabad (2). Gurugram follows if Hyderabad clears its bar.
