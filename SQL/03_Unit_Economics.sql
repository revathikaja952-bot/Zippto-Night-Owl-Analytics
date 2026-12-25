/* M2 - corrected version of the original three-query analysis.
   Uses dbo.Orders_Analysis, dbo.cost_rider_by_hour and dbo.stores directly.
   Post-launch: 2026-09-28 <= business_date < 2026-11-23.
   Primary = cost-sheet formula; sensitivity subtracts 22% of linked refunds.
   Only session-local temporary tables are created. Does not replace the Power BI view.
*/
SET NOCOUNT ON;
DROP TABLE IF EXISTS #m2_delivered;
DROP TABLE IF EXISTS #m2_calendar;
DROP TABLE IF EXISTS #m2_economics;
DROP TABLE IF EXISTS #m2_components;

-- Original delivered/refund cohorts; preserve order-level refund linkage.
WITH refunds AS (
    SELECT LEFT(order_id,LEN(order_id)-2) original_order_id,
           SUM(-CONVERT(decimal(19,2),gmv)) refund_gmv
    FROM dbo.Orders_Analysis
    WHERE UPPER(status)='REFUNDED' AND LOWER(CONVERT(varchar(10),is_test)) IN ('false','0')
      AND rn=1 AND RIGHT(order_id,2)='-R'
    GROUP BY LEFT(order_id,LEN(order_id)-2)
)
SELECT o.order_id,o.city,o.store_id,CAST(o.business_date AS date) business_date,o.order_hour,
    CASE WHEN o.order_hour BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END day_period,
    CASE WHEN o.order_hour BETWEEN 0 AND 3 THEN '00-03 Night'
         WHEN o.order_hour BETWEEN 4 AND 7 THEN '04-07'
         WHEN o.order_hour BETWEEN 8 AND 11 THEN '08-11'
         WHEN o.order_hour BETWEEN 12 AND 15 THEN '12-15'
         WHEN o.order_hour BETWEEN 16 AND 19 THEN '16-19' ELSE '20-23' END hour_band,
    CAST(o.gmv AS decimal(19,2)) gmv,
    CAST(o.discount AS decimal(19,2)) discount,
    CAST(o.delivery_fee AS decimal(19,2)) delivery_fee,
    CAST(c.rider_cost_per_order AS decimal(19,2)) rider_cost,
    CAST(7.0 AS decimal(19,2)) packaging_cost,
    COALESCE(r.refund_gmv,0) refund_gmv,
    CASE WHEN LOWER(CONVERT(varchar(10),s.night_enabled)) IN ('true','1') THEN 1 ELSE 0 END night_enabled
INTO #m2_delivered
FROM dbo.Orders_Analysis o
JOIN dbo.cost_rider_by_hour c ON c.hour=o.order_hour
JOIN dbo.stores s ON s.store_id=o.store_id
LEFT JOIN refunds r ON r.original_order_id=o.order_id
WHERE UPPER(o.status)='DELIVERED' AND LOWER(CONVERT(varchar(10),o.is_test)) IN ('false','0')
  AND o.rn=1 AND o.business_date>='20260928' AND o.business_date<'20261123';

-- Explicit 56-night calendar: four enabled stores per city; zero-order nights still cost money.
WITH dates AS (
    SELECT CONVERT(date,'20260928') business_date
    UNION ALL SELECT DATEADD(day,1,business_date) FROM dates WHERE business_date<'20261122'
), store_night_orders AS (
    SELECT store_id,business_date,COUNT(*) delivered_orders
    FROM #m2_delivered WHERE day_period='Night'
    GROUP BY store_id,business_date
)
SELECT s.city,s.store_id,d.business_date,COALESCE(n.delivered_orders,0) delivered_orders,
       CAST(2300.0 AS decimal(19,2)) store_cost
INTO #m2_calendar
FROM dbo.stores s CROSS JOIN dates d
LEFT JOIN store_night_orders n ON n.store_id=s.store_id AND n.business_date=d.business_date
WHERE LOWER(CONVERT(varchar(10),s.night_enabled)) IN ('true','1')
OPTION (MAXRECURSION 100);

SELECT city,COUNT(DISTINCT store_id) night_stores,COUNT(DISTINCT business_date) total_nights,
       COUNT(*) store_nights,SUM(CASE WHEN delivered_orders=0 THEN 1 ELSE 0 END) empty_store_nights,
       SUM(store_cost) total_store_cost
FROM #m2_calendar GROUP BY city ORDER BY city;
-- Expected: 4 stores x 56 = 224 store-nights, 0 empty, INR 515200 per city.

SELECT d.*,0.22*(gmv-discount)+delivery_fee AS net_revenue,
       CASE WHEN d.day_period='Night' AND d.night_enabled=1
            THEN CAST(n.store_cost AS decimal(19,8))/NULLIF(n.delivered_orders,0) ELSE 0 END AS allocated_store_cost
INTO #m2_economics
FROM #m2_delivered d
LEFT JOIN #m2_calendar n ON n.store_id=d.store_id AND n.business_date=d.business_date;

-- Include empty-store-night fixed costs; assign them to the Night band, not an arbitrary order hour.
SELECT city,day_period,order_hour,hour_band,1 AS delivered_orders,
       gmv,discount,delivery_fee,net_revenue,rider_cost,packaging_cost,
       allocated_store_cost AS store_cost,refund_gmv
INTO #m2_components
FROM #m2_economics
UNION ALL
SELECT city,'Night',NULL,'00-03 Night',0,0,0,0,0,0,0,store_cost,0
FROM #m2_calendar WHERE delivered_orders=0;

-- QUERY 1 (original analysis): contribution margin by city and Day/Night, plus period totals.
WITH a AS (
 SELECT city,day_period,SUM(delivered_orders) delivered_orders,SUM(gmv) gmv,
        SUM(discount) discount,SUM(delivery_fee) delivery_fee,SUM(net_revenue) net_revenue,
        SUM(rider_cost) rider_cost,SUM(packaging_cost) packaging_cost,
        SUM(store_cost) total_store_cost,SUM(refund_gmv) refund_gmv
 FROM #m2_components GROUP BY GROUPING SETS ((city,day_period),(day_period))
)
SELECT COALESCE(city,'ALL CITIES') city,day_period,delivered_orders,gmv,discount,delivery_fee,
       net_revenue,rider_cost,packaging_cost,ROUND(total_store_cost,2) total_store_cost,
       ROUND(0.22*refund_gmv,2) refund_margin_impact,
       net_revenue-rider_cost-packaging_cost-total_store_cost AS base_contribution_margin,
       net_revenue-rider_cost-packaging_cost-total_store_cost-0.22*refund_gmv AS refund_adjusted_contribution_margin,
       ROUND((net_revenue-rider_cost-packaging_cost-total_store_cost)/NULLIF(delivered_orders,0),2) contribution_per_order,
       ROUND((net_revenue-rider_cost-packaging_cost-total_store_cost-0.22*refund_gmv)/NULLIF(delivered_orders,0),2) refund_adjusted_margin_per_order
FROM a ORDER BY city,day_period;
-- Expected overall: Day 97.17 / 94.88; Night -21.52 / -24.36 (base / sensitivity).

-- QUERY 2 (original city/hour detail, plus required four-hour band).
-- NULL order hour in Hour scope represents only empty-store-night cost, if any.
WITH a AS (
 SELECT city,day_period,hour_band,order_hour,GROUPING(order_hour) is_band_total,
        SUM(delivered_orders) delivered_orders,SUM(net_revenue) net_revenue,
        SUM(rider_cost) rider_cost,SUM(packaging_cost) packaging_cost,
        SUM(store_cost) total_store_cost,SUM(refund_gmv) refund_gmv
 FROM #m2_components
 GROUP BY GROUPING SETS ((city,day_period,hour_band,order_hour),(city,day_period,hour_band))
)
SELECT city,day_period,hour_band,order_hour,
       CASE WHEN is_band_total=1 THEN 'Hour band' ELSE 'Hour' END scope,
       delivered_orders,net_revenue,rider_cost,packaging_cost,ROUND(total_store_cost,2) total_store_cost,
       ROUND(0.22*refund_gmv,2) refund_margin_impact,
       ROUND((net_revenue-rider_cost-packaging_cost-total_store_cost)/NULLIF(delivered_orders,0),2) contribution_per_order,
       ROUND((net_revenue-rider_cost-packaging_cost-total_store_cost-0.22*refund_gmv)/NULLIF(delivered_orders,0),2) refund_adjusted_margin_per_order
FROM a ORDER BY city,hour_band,is_band_total,order_hour;

-- QUERY 3 (original refund validation): match refunds to post-launch delivered original orders.
SELECT COUNT(*) matched_post_launch_refunds,
       ROUND(SUM(-CONVERT(decimal(19,2),r.gmv)),2) total_refund_amount
FROM dbo.Orders_Analysis r
JOIN #m2_delivered o ON RIGHT(r.order_id,2)='-R' AND LEFT(r.order_id,LEN(r.order_id)-2)=o.order_id
WHERE UPPER(r.status)='REFUNDED' AND LOWER(CONVERT(varchar(10),r.is_test)) IN ('false','0') AND r.rn=1;
-- Expected 5,677 matched refund records, INR 1,882,781.03.
