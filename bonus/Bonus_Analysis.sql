-- Bonus 1: night buyers' daytime behavior (descriptive, not causal).
WITH activity AS (
 SELECT customer_id,SUM(CASE WHEN day_period='Night' THEN 1 ELSE 0 END) night_orders,
        SUM(CASE WHEN day_period='Day' THEN 1 ELSE 0 END) day_orders
 FROM dbo.vw_M5_Dashboard_Orders
 WHERE business_date>='20260928' AND business_date<'20261123'
 GROUP BY customer_id
), assigned AS (
 SELECT a.customer_id,CASE WHEN COALESCE(v.night_orders,0)>0 THEN 'Night buyer' ELSE 'Non-night buyer' END buyer_group,
        COALESCE(v.day_orders,0) day_orders
 FROM dbo.experiment_assignment a LEFT JOIN activity v ON a.customer_id=v.customer_id
)
SELECT buyer_group,COUNT(*) assigned_users,
       AVG(CONVERT(decimal(19,8),day_orders)) day_orders_per_user
FROM assigned GROUP BY buyer_group;
-- Expected: night buyers 8968, 3.4391; non-night buyers 33032, 3.4373.

-- Bonus 2: eight-week mean baseline forecast for the four following weeks.
-- Forecast assumes unchanged operating policy/capacity; not a causal policy forecast.
DROP TABLE IF EXISTS #bonus_weekly;
WITH weeks AS (
 SELECT 1 experiment_week UNION ALL SELECT experiment_week+1 FROM weeks WHERE experiment_week<8
), actual AS (
 SELECT experiment_week_number,COUNT(*) night_orders
 FROM dbo.vw_M5_Dashboard_Orders
 WHERE day_period='Night' AND business_date>='20260928' AND business_date<'20261123'
 GROUP BY experiment_week_number
)
SELECT w.experiment_week,COALESCE(a.night_orders,0) night_orders
INTO #bonus_weekly FROM weeks w LEFT JOIN actual a ON w.experiment_week=a.experiment_week_number;
SELECT * FROM #bonus_weekly ORDER BY experiment_week;
WITH next_weeks AS (SELECT 0 n UNION ALL SELECT n+1 FROM next_weeks WHERE n<3),
 model AS (SELECT AVG(CONVERT(decimal(19,4),night_orders)) forecast FROM #bonus_weekly)
SELECT DATEADD(day,7*n,CONVERT(date,'20261123')) week_start,forecast forecast_night_orders
FROM next_weeks CROSS JOIN model ORDER BY week_start;
-- Hold-out check: fit the mean on weeks 1-6 only, test on weeks 7-8.
WITH train AS (SELECT AVG(CONVERT(decimal(19,4),night_orders)) prediction FROM #bonus_weekly WHERE experiment_week<=6)
SELECT AVG(ABS(w.night_orders-t.prediction)) holdout_mae
FROM #bonus_weekly w CROSS JOIN train t WHERE w.experiment_week>=7;
-- Forecast 3667.875/week; holdout MAE approximately 153.83 orders.
