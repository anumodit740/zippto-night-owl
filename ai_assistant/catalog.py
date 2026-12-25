"""Semantic catalog given to the LLM: tables, columns, validated metric definitions."""

SCHEMA = """
DuckDB database (read-only). All money in INR. All timestamps IST. Data = cleaned DELIVERED orders,
16 weeks (2026-08-03 .. 2026-11-22). Night launched 2026-09-28 (week 9).

TABLE orders  -- one row per cleaned delivered order (316,981 rows) with unit economics
  order_id, customer_id, store_id, city ('Bengaluru','Mumbai','Gurugram','Hyderabad'),
  order_ts_ist TIMESTAMP, order_date TIMESTAMP (IST date), hour_ist INT (0-23),
  hour_band ('00-04 Night','04-06 Early','06-12 Morning','12-17 Afternoon','17-22 Evening','22-24 Late'),
  period ('Night' = 00:00-03:59 IST, else 'Day'), is_night BOOL, is_post_launch BOOL (>= 2026-09-28),
  week_num INT (1-16; 9-16 = since launch), experiment_group ('free_delivery','control'),
  promo_code ('', 'SAVE15', 'NIGHT15'), gmv, discount, delivery_fee, refund_amount (refund linked to this order),
  goods_margin (=22% x (gmv-discount)), net_revenue (= goods_margin + delivery_fee),
  rider_cost (by IST hour), packaging_cost (7), variable_cm (= net_revenue - rider_cost - packaging_cost),
  store_cost_alloc (night store cost INR 2,300 per night-enabled store-night spread over its orders; 0 for day),
  cm (= variable_cm - store_cost_alloc), promised_minutes, delivered_minutes, on_time BOOL,
  signup_cohort ('<3m','3-6m','6-12m','12m+' tenure at launch)

TABLE store_nights  -- one row per night-enabled store x night since launch (896 rows, incl. zero-order nights)
  store_id, city, night_date, week_num, weekday, n_orders, gmv, store_cost (2300), cost_per_order, unabsorbed_cost

TABLE experiment_users  -- one row per ASSIGNED user (42,000), outcomes since launch, zero-order users included
  customer_id, experiment_group, city, signup_cohort, pre_orders, pre_gmv, pre_active,
  night_orders, day_orders, total_orders, night_gmv, night_net_revenue, night_variable_cm,
  total_net_revenue, total_variable_cm, night_converted (0/1), night_repeat (0/1 = >=2 night orders),
  night_active_w9_12, night_active_w13_16

TABLE stores (store_id, city, night_enabled BOOL)      TABLE rider_cost_by_hour (hour, rider_cost_per_order)

VIEW city_night_pnl     city, night_orders, gmv, net_revenue, rider_cost, packaging_cost, variable_cm, store_cost, cm, cm_per_order
VIEW hourly_pnl         hour_ist, period, orders, aov, net_revenue, rider_cost, store_cost, cm, cm_per_order   (since launch)
VIEW experiment_summary experiment_group, assigned_users, night_orders, night_orders_per_user, night_conversion,
                        day_orders_per_user, night_variable_cm_per_user, total_variable_cm_per_user

VALIDATED ANALYSIS TABLES (outputs of the tested pipeline - prefer them over recomputing)
TABLE store_break_even      store_id, city, orders, avg_orders_per_night, vcm_po, vcm_po_paid, break_even_orders,
                            break_even_orders_if_all_paid, gap_orders_per_night, night_cm (8 weeks), cm_po,
                            share_nights_above_be, status
TABLE city_recommendations  city, category ('Expand','Maintain','Optimize','Restrict'), confidence, recommended_night_stores,
                            action, observed_night_cm_8wk, observed_cm_per_night_order, observed_orders_per_store_night,
                            paid_break_even_orders, weekly_night_order_trend_pct, cm_all_pay_4_stores_base,
                            cm_recommended_conservative, cm_recommended_base, cm_recommended_optimistic (HYPOTHETICAL),
                            retention_break_even, evidence, assumptions
TABLE experiment_results    metric, treatment_mean, control_mean, abs_diff, ci_low, ci_high, p_value, rel_lift_pct,
                            rel_lift_ci_low, rel_lift_ci_high, n_t, n_c   (Welch tests, ITT, 95% CI)
TABLE experiment_weekly     week_num (9-16), treatment_mean, control_mean, rel_lift_pct, rel_lift_ci_low, rel_lift_ci_high,
                            p_value, n_t, n_c   (night orders per assigned user, by week)
TABLE forecast_daily        date, series ('Total' or a city), model, forecast, lo80, hi80, lo95, hi95, label ('FORECAST')
                            -- 28 days after the data ends (2026-11-23 .. 2026-12-20). Always call it a forecast.
TABLE forecast_accuracy     backtest scores per series and model (MAE, RMSE, WAPE, bias)
TABLE scenario_presets      scenario, kind ('OBSERVED'/'HYPOTHETICAL'), assumptions, night_orders, net_revenue,
                            total_operating_cost, cm, break_even_orders_per_store_night, cm_vs_observed, cm_<city>
TABLE scenarios             scenario, night_orders, night_cm_8wk, cm_per_order, cm_<city>   (HYPOTHETICAL what-ifs A-H)
TABLE customer_segments     segment, customers, avg_orders, avg_night_orders, avg_night_share, avg_discount_share,
                            total_cm, avg_cm, night_cm_total, share_of_customers, share_of_cm, recommended_action
TABLE segment_validation    segment, rule, customers, holdout_metric, segment_mean, comparison_mean, comparison,
                            p_holm, validated   (only validated segments should be presented as real)
TABLE cost_waterfall        period, step, total_inr, per_order_inr   (since launch)

RULES
- Never return customer_id or order_id, never SELECT *: aggregate (COUNT, SUM, top-N by a metric).
- Label simulator and recommendation P&L as HYPOTHETICAL and forecasts as FORECAST.
- "since launch" => WHERE is_post_launch. Night => is_night. Use orders for order metrics.
- Contribution margin per night order must include the FULL store cost: use city_night_pnl, or
  (SUM(variable_cm) - SUM(store_cost) from store_nights) / orders. SUM(cm) from orders gives the same total
  because every store-night had orders.
- Experiment metrics per user must use experiment_users (all assigned users are the denominator).
- Repeat rate = among customers with >=1 night order since launch, share with >=2 night orders.
- Refund rate = SUM(refund_amount)/SUM(gmv). On-time % = AVG(CASE WHEN on_time THEN 1 ELSE 0 END).
"""

EXAMPLES = [
    ("Which city loses the most money at night?",
     "SELECT city, night_orders, ROUND(cm, 0) AS night_cm_inr, ROUND(cm_per_order, 2) AS cm_per_night_order "
     "FROM city_night_pnl ORDER BY cm_per_order"),
    ("What is the night repeat rate?",
     "WITH c AS (SELECT customer_id, COUNT(*) AS n FROM orders WHERE is_post_launch AND is_night GROUP BY 1) "
     "SELECT COUNT(*) AS night_customers, SUM(CASE WHEN n >= 2 THEN 1 ELSE 0 END) AS repeaters, "
     "ROUND(100.0 * AVG(CASE WHEN n >= 2 THEN 1 ELSE 0 END), 2) AS repeat_rate_pct FROM c"),
]
