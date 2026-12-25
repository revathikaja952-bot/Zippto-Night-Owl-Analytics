/* M3 - all questions executable. Uses existing dbo.vw_M5_Dashboard_Orders and dbo raw/dimensions.
   Initialize view via 04_Dashboard_View.sql only if missing. No permanent changes.
   Post-launch cohort: original delivered order dated >= 20260928 and < 20261123.
   Refunds follow original delivered order, even if refund transaction is later.
*/
-- Q1
SELECT COUNT(*) delivered_orders_all_16_weeks FROM dbo.vw_M5_Dashboard_Orders;

-- Q2
SELECT city,SUM(gmv)-SUM(ABS(COALESCE(refund_amount,0))) net_gmv
FROM dbo.vw_M5_Dashboard_Orders
WHERE business_date>='20260928' AND business_date<'20261123'
GROUP BY city ORDER BY net_gmv DESC;

-- Q3
SELECT COUNT(*) total_delivered_orders,
 SUM(CASE WHEN day_period='Night' THEN 1 ELSE 0 END) night_orders,
 100.0*SUM(CASE WHEN day_period='Night' THEN 1 ELSE 0 END)/NULLIF(COUNT(*),0) night_order_pct
FROM dbo.vw_M5_Dashboard_Orders WHERE business_date>='20260928' AND business_date<'20261123';

-- Q4
SELECT day_period,COUNT(*) delivered_orders,AVG(gmv) aov
FROM dbo.vw_M5_Dashboard_Orders WHERE business_date>='20260928' AND business_date<'20261123'
GROUP BY day_period ORDER BY day_period;

-- Q5
SELECT day_period,COUNT(*) delivered_orders,SUM(CONVERT(int,on_time_flag)) on_time_orders,
 100.0*SUM(CONVERT(int,on_time_flag))/NULLIF(SUM(CONVERT(int,on_time_eligible)),0) on_time_pct
FROM dbo.vw_M5_Dashboard_Orders WHERE business_date>='20260928' AND business_date<'20261123'
GROUP BY day_period ORDER BY day_period;

-- Q6
WITH base AS (
 SELECT day_period,COUNT(*) orders,
 SUM(0.22*(gmv-discount)+delivery_fee-rider_cost-7.0) variable_base,
 SUM(ABS(COALESCE(refund_amount,0))) refund_gmv
 FROM dbo.vw_M5_Dashboard_Orders WHERE business_date>='20260928' AND business_date<'20261123'
 GROUP BY day_period
), cost AS (
 SELECT COUNT(*)*2300.0*DATEDIFF(day,'20260928','20261123') night_fixed_cost
 FROM dbo.stores WHERE LOWER(LTRIM(RTRIM(CONVERT(varchar(10),night_enabled)))) IN ('true','1')
)
SELECT day_period,orders,
 ROUND((variable_base-CASE WHEN day_period='Night' THEN night_fixed_cost ELSE 0 END)/NULLIF(orders,0),2) contribution_per_order,
 ROUND((variable_base-CASE WHEN day_period='Night' THEN night_fixed_cost ELSE 0 END-0.22*refund_gmv)/NULLIF(orders,0),2) refund_adjusted_margin_per_order
FROM base CROSS JOIN cost ORDER BY day_period;

-- Q7
WITH margins AS (
 SELECT city,COUNT(*) night_orders,SUM(0.22*(gmv-discount)+delivery_fee-rider_cost-7.0) variable_base,
 SUM(ABS(COALESCE(refund_amount,0))) refund_gmv
 FROM dbo.vw_M5_Dashboard_Orders WHERE day_period='Night' AND business_date>='20260928' AND business_date<'20261123'
 GROUP BY city
), cost AS (
 SELECT city,COUNT(*)*2300.0*DATEDIFF(day,'20260928','20261123') fixed_cost
 FROM dbo.stores WHERE LOWER(LTRIM(RTRIM(CONVERT(varchar(10),night_enabled)))) IN ('true','1') GROUP BY city
)
SELECT TOP(1) m.city,m.night_orders,
 ROUND((m.variable_base-c.fixed_cost)/NULLIF(m.night_orders,0),2) contribution_per_order,
 ROUND((m.variable_base-c.fixed_cost-0.22*m.refund_gmv)/NULLIF(m.night_orders,0),2) refund_adjusted_margin_per_order
FROM margins m JOIN cost c ON m.city=c.city
ORDER BY (m.variable_base-c.fixed_cost)/NULLIF(m.night_orders,0),m.city;

-- Q8
WITH buyers AS (
 SELECT customer_id,COUNT(*) night_orders FROM dbo.vw_M5_Dashboard_Orders
 WHERE day_period='Night' AND business_date>='20260928' AND business_date<'20261123' GROUP BY customer_id
)
SELECT COUNT(*) total_night_buyers,SUM(CASE WHEN night_orders>=2 THEN 1 ELSE 0 END) repeat_night_buyers,
 100.0*SUM(CASE WHEN night_orders>=2 THEN 1 ELSE 0 END)/NULLIF(COUNT(*),0) night_repeat_pct
FROM buyers;

-- Q9
SELECT day_period,SUM(gmv) delivered_gmv,SUM(ABS(COALESCE(refund_amount,0))) refund_gmv,
 100.0*SUM(ABS(COALESCE(refund_amount,0)))/NULLIF(SUM(gmv),0) refund_pct
FROM dbo.vw_M5_Dashboard_Orders WHERE business_date>='20260928' AND business_date<'20261123'
GROUP BY day_period ORDER BY day_period;

-- Q10
SELECT COUNT(*)-COUNT(DISTINCT order_id) AS duplicate_rows_removed FROM dbo.orders;

-- Q11
SELECT COUNT(*) AS raw_utc_rows FROM dbo.orders
WHERE RIGHT(RTRIM(CONVERT(varchar(40),created_at)),1)='Z';

-- Q12
WITH users AS (
 SELECT customer_id,experiment_group FROM dbo.experiment_assignment
), buyer_orders AS (
 SELECT customer_id,COUNT(*) night_orders FROM dbo.vw_M5_Dashboard_Orders
 WHERE day_period='Night' AND business_date>='20260928' AND business_date<'20261123'
 GROUP BY customer_id
), groups AS (
 SELECT u.experiment_group,COUNT(*) assigned_users,SUM(COALESCE(b.night_orders,0)) total_night_orders,
 CONVERT(decimal(19,10),SUM(COALESCE(b.night_orders,0)))/NULLIF(COUNT(*),0) orders_per_assigned_user
 FROM users u LEFT JOIN buyer_orders b ON b.customer_id=u.customer_id GROUP BY u.experiment_group
)
SELECT experiment_group,assigned_users,total_night_orders,orders_per_assigned_user,
 100.0*(MAX(CASE WHEN experiment_group='free_delivery' THEN orders_per_assigned_user END) OVER()/
 NULLIF(MAX(CASE WHEN experiment_group='control' THEN orders_per_assigned_user END) OVER(),0)-1) lift_pct
FROM groups ORDER BY experiment_group;
