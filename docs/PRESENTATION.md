# Presentation pack

## Five-minute script (about 650 words)

**0:00 – The question (30 s)**
"Zippto opened 16 dark stores from midnight to 4 a.m. and gave half its customers free night delivery. After eight weeks the CFO asks one thing: are nights making money? Short answer: no. They lost six point three lakh rupees. Here is how we know, why it happens, and what to do."

**0:30 – Trusting the data (60 s)**
"Before any number, the data. 340,000 raw rows, and a third of them came from the legacy POS stamped in UTC while the app uses IST. The night window is defined in IST, so this matters: without conversion, 17,710 orders move between night and day, and 3,490 'night orders' appear before night delivery even existed. That is the check that proves the conversion right: after it, pre-launch night orders are exactly zero.
We also normalised 13 spellings of 4 cities. We removed 3,702 duplicates, and two-thirds of those are the same order re-sent in UTC or with another city spelling, so a simple DISTINCT misses them. We split out refunds as their own table, linked to the original order, and removed 900 test orders. Nothing is deleted silently: every row is accounted for in an audit log. Every rule is implemented twice, once in Python and once in pure SQL, and the 12 answers match on all 27 checks."

**1:30 – The money (75 s)**
"Contribution margin per order: 22% of goods net of discount, plus the delivery fee, minus rider cost (₹58 at night against ₹34 by day), minus ₹7 packaging, minus the night store cost.
That last item is the story. Each night order makes ₹48.71 before store cost. But every night-enabled store costs ₹2,300 per night whether it gets 5 orders or 50. Stores average 32.7 orders a night, so that's ₹70 per order. Break-even is 47. Fifteen of sixteen stores are below it.
The result is −₹21.52 per night order against +₹97 by day. The loss is concentrated: Hyderabad and Gurugram run four night stores each at about 22 orders a night and cause 84% of the loss. Bengaluru and Mumbai are near break-even, and when customers pay the ₹25 fee they are profitable."

**2:45 – The experiment (75 s)**
"Free delivery was a proper randomised test: 42,000 customers, no sample-ratio mismatch, balanced on pre-launch behaviour. We measure night orders per *assigned* user, so the people who never ordered count too.
Free delivery lifts night orders 14.85%, with a confidence interval from 10 to 20%, robust to bootstrap, Poisson and regression adjustment. But look at it week by week: +32% in the first two weeks, +3.7% in the last two. That's novelty. It also mostly made existing night users order more; it didn't bring new ones.
And each free order gives up the ₹25 fee, so night margin per user drops 31%. Free delivery would need a 66% lift to pay for itself. It got 15%, and that is falling."

**4:00 – Recommendation (45 s)**
"Three moves. One: end free night delivery. That is backed by the experiment and low risk. Two: keep nights in Bengaluru and Mumbai. Three: in Hyderabad and Gurugram, go from four night stores to two.
Our simulator, which reproduces today's P&L exactly, takes the night P&L from −6.3 lakh to about +0.9 lakh per eight weeks. That depends on about 90% of demand following the remaining stores, and the margin is thin, so run it as a four-week pilot in Hyderabad first."

**4:45 – Close (15 s)**
"Everything here — dashboard, SQL, report — rebuilds from raw data with one command and 52 tests. Happy to show any number live."

## Two-minute executive pitch

"Night delivery is losing ₹6.3 lakh every eight weeks: −₹21.52 per order, against +₹97 by day. The cause isn't small baskets or slow riders; nights are actually more on-time. It's a ₹2,300 fixed cost per store per night that needs 47 orders to cover, and stores average 33. Hyderabad and Gurugram, with 22 orders a night, cause 84% of the loss.
Free delivery made it worse. It's a real effect, +15% more night orders in a clean randomised test, but it's novelty: +32% in week one, under 4% by week eight. And every free order gives up ₹25. It would need a 66% lift to break even.
So: charge everyone ₹25, keep Bengaluru and Mumbai, and consolidate Hyderabad and Gurugram to two night stores each, piloted first. Modelled result: from −6.3 lakh to about +0.9 lakh per eight weeks. The numbers reconcile to the rupee between SQL and Python, and the dashboard lets you test any assumption live."

## Live demo sequence (3–4 minutes)

| # | Page / action | Say |
|---|---|---|
| 1 | **Executive Overview** | "Night CM −₹21.52 vs day +₹97. Same numbers as the 12 answers." |
| 2 | Sidebar: City = Hyderabad, Night/Day = Night | "Filters drive every KPI: −₹52 per order here." Reset the filters. |
| 3 | **Hourly Unit Economics** | "Every night hour loses about the same ₹21, so it's a fixed-cost problem, not an hour problem." |
| 4 | **City Profitability**, store-night heatmap | "Almost every Hyderabad and Gurugram store-night is red." |
| 5 | **Experiment Analysis** | SRM and balance → lift with CI → weekly novelty chart → forest plot (margin down). |
| 6 | **What-if Simulator** | "Defaults reproduce today exactly (Δ ₹0)." Set free share to 0%, steady-state lift, Hyderabad/Gurugram stores to 2 → about +₹0.9 lakh. Drag the retention slider to 80% → Hyderabad and Gurugram turn negative (closing them would beat consolidating), "which is why it's a pilot". |
| 7 | **Data Quality** | "Row accounting and audit log; naive vs cleaned: −₹33 vs −₹21." |
| 8 | **Ask the Data** | Ask "Which city loses the most money at night?" → the SQL is shown. Then try "DROP TABLE orders" → blocked. |
| 9 | **Demand Forecast** | "About 505 orders a night, flat; SES beats seasonal naive on backtest." |

## Five strongest findings

1. **A third of the timestamps are UTC.** Fixing them moves about 5,200 orders into the night window and changes night CM from −₹33 to −₹21. The proof: pre-launch night orders fall to exactly 0.
2. **Break-even is 47 orders per store-night against 32.7 actual.** The loss is a fixed-cost utilisation problem, with 84% of it in two cities.
3. **The free-delivery lift is real but decays from +32% to +3.7%** (treatment × week slope p ≈ 10⁻¹³). It is novelty, not habit.
4. **The 86% "repeat rate" is not loyalty.** Night order counts fit a Poisson distribution with λ ≈ 3.1; high repeat is what that frequency produces, and segments have no hold-out predictive power.
5. **Paid-fee Bengaluru and Mumbai nights make money** (+₹10.58 and +₹4.31 per order). Night service is fixable, not hopeless.
