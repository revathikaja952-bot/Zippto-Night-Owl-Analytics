/* M1: reproducible cleaning/audit from already-imported dbo.orders.
   Uses temporary tables by default. NEVER drops or overwrites dbo tables.
   Set @CreateMissingCleanTables=1 ONLY on a fresh database with all 3 absent.
   Expected v1.1: raw 340249, dedup 336547, non-test 335647, delivered 316981.
*/
SET NOCOUNT ON;
DECLARE @CreateMissingCleanTables bit = 0;
IF OBJECT_ID('dbo.orders','U') IS NULL
    THROW 50001, 'Import the original orders.csv to dbo.orders first.', 1;
DROP TABLE IF EXISTS #m1_standardized;
DROP TABLE IF EXISTS #m1_dedup;
DROP TABLE IF EXISTS #m1_analysis;

-- M1.1 raw metrics: duplicate keys vs excess rows (preserve refund -R IDs).
WITH counts AS (SELECT order_id,COUNT(*) AS occurrences FROM dbo.orders GROUP BY order_id)
SELECT SUM(occurrences) raw_rows,COUNT(*) unique_ids,
 SUM(CASE WHEN occurrences>1 THEN 1 ELSE 0 END) duplicate_id_groups,
 SUM(CASE WHEN occurrences>1 THEN occurrences ELSE 0 END) rows_in_duplicate_groups,
 SUM(occurrences-1) excess_rows
FROM counts;
SELECT COUNT(*) raw_utc_rows FROM dbo.orders
WHERE RIGHT(RTRIM(CONVERT(varchar(40),created_at)),1)='Z';
SELECT source_system,COUNT(*) raw_rows FROM dbo.orders GROUP BY source_system;
SELECT CONVERT(varchar(80),city) COLLATE Latin1_General_100_BIN2 raw_city,COUNT(*) raw_rows
FROM dbo.orders GROUP BY CONVERT(varchar(80),city) COLLATE Latin1_General_100_BIN2;
SELECT status,is_test,COUNT(*) raw_rows FROM dbo.orders GROUP BY status,is_test;
SELECT SUM(CASE WHEN NULLIF(LTRIM(RTRIM(CONVERT(varchar(100),promo_code))),'') IS NULL THEN 1 ELSE 0 END) blank_promo_codes,
 SUM(CASE WHEN NULLIF(LTRIM(RTRIM(CONVERT(varchar(30),delivered_minutes))),'') IS NULL THEN 1 ELSE 0 END) blank_delivery_minutes
FROM dbo.orders;

-- M1.2 normalize before dedup: only legacy UTC values receive +330 min.
-- Raw created_at must retain its source strings (Z is evidence of UTC).
SELECT
    CONVERT(varchar(40),order_id) order_id,
    CONVERT(varchar(40),customer_id) customer_id,
    CONVERT(varchar(40),store_id) store_id,
    CONVERT(varchar(40),rider_id) rider_id,
    CASE LOWER(LTRIM(RTRIM(CONVERT(varchar(80),city))))
     WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
     WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
     WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
     WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' ELSE NULL END city,
    CONVERT(varchar(40),created_at) created_at,
    LOWER(LTRIM(RTRIM(source_system))) source_system,
    UPPER(LTRIM(RTRIM(status))) status,
    TRY_CONVERT(decimal(19,2),gmv) gmv,
    TRY_CONVERT(decimal(19,2),discount) discount,
    TRY_CONVERT(decimal(19,2),delivery_fee) delivery_fee,
    NULLIF(CONVERT(varchar(100),promo_code),'') promo_code,
    TRY_CONVERT(decimal(12,2),promised_minutes) promised_minutes,
    TRY_CONVERT(decimal(12,2),NULLIF(CONVERT(varchar(30),delivered_minutes),'')) delivered_minutes,
    CASE WHEN LOWER(LTRIM(RTRIM(CONVERT(varchar(10),is_test)))) IN ('true','1') THEN 'True'
         WHEN LOWER(LTRIM(RTRIM(CONVERT(varchar(10),is_test)))) IN ('false','0') THEN 'False'
         ELSE NULL END is_test,
    DATEADD(minute,
      CASE WHEN LOWER(LTRIM(RTRIM(source_system)))='legacy_pos' THEN 330 ELSE 0 END,
      TRY_CONVERT(datetime2(0),REPLACE(REPLACE(RTRIM(CONVERT(varchar(40),created_at)),'T',' '),'Z',''),120)
    ) created_at_ist
INTO #m1_standardized
FROM dbo.orders;
IF EXISTS (SELECT 1 FROM #m1_standardized WHERE order_id IS NULL OR city IS NULL OR created_at_ist IS NULL
    OR is_test IS NULL OR gmv IS NULL OR discount IS NULL OR delivery_fee IS NULL
    OR source_system NOT IN ('app','legacy_pos') OR status NOT IN ('DELIVERED','CANCELLED','REFUNDED')
    OR (source_system='legacy_pos' AND RIGHT(created_at,1)<>'Z')
    OR (source_system='app' AND RIGHT(created_at,1)='Z'))
    THROW 50002,'Unexpected raw values: inspect before continuing.',1;
SELECT COUNT(*) AS changed_city_rows
FROM dbo.orders o
CROSS APPLY(VALUES(CASE LOWER(LTRIM(RTRIM(CONVERT(varchar(80),o.city))))
 WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
 WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
 WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
 WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END)) c(city_clean)
WHERE CONVERT(varchar(80),o.city) COLLATE Latin1_General_100_BIN2 <> c.city_clean COLLATE Latin1_General_100_BIN2
 OR DATALENGTH(CONVERT(varchar(80),o.city))<>DATALENGTH(c.city_clean);

-- Check same ID has identical normalized business payload before choosing a row.
IF EXISTS (
 SELECT order_id FROM (
   SELECT DISTINCT order_id,customer_id,store_id,rider_id,city,created_at_ist,status,gmv,discount,delivery_fee,
                   promo_code,promised_minutes,delivered_minutes,is_test
   FROM #m1_standardized
 ) x GROUP BY order_id HAVING COUNT(*)>1
)
 THROW 50003,'Conflicting normalized duplicate payload: inspect rather than arbitrarily delete.',1;
WITH ranked AS (
 SELECT *,ROW_NUMBER() OVER(PARTITION BY order_id ORDER BY CASE WHEN source_system='app' THEN 0 ELSE 1 END,
                                         created_at,city) rn
 FROM #m1_standardized
)
SELECT * INTO #m1_dedup FROM ranked WHERE rn=1;

-- M1.3 exclude flagged tests, retain CANCELLED/REFUNDED separately as known states.
SELECT *,CAST(created_at_ist AS date) business_date,DATEPART(hour,created_at_ist) order_hour,
 CASE WHEN DATEPART(hour,created_at_ist)<4 THEN 'Night' ELSE 'Day' END day_period,
 CASE WHEN created_at_ist>='20260928' THEN 'Post_Launch' ELSE 'Pre_Launch' END experiment_period,
 CASE WHEN DATEPART(hour,created_at_ist)<4 THEN 1 ELSE 0 END is_midnight_order
INTO #m1_analysis FROM #m1_dedup WHERE is_test='False';
SELECT (SELECT COUNT(*) FROM #m1_standardized) standardized_rows,
 (SELECT COUNT(*) FROM #m1_dedup) dedup_rows,
 (SELECT COUNT(*) FROM #m1_dedup WHERE is_test='True') removed_test,
 (SELECT COUNT(*) FROM #m1_analysis) clean_non_test_rows;
SELECT status,COUNT(*) rows_after_cleaning FROM #m1_analysis GROUP BY status;
SELECT COUNT(*) delivered_orders,COUNT(DISTINCT order_id) unique_delivered_orders,
 SUM(CASE WHEN delivered_minutes IS NULL OR promised_minutes IS NULL THEN 1 ELSE 0 END) missing_delivery_times,
 SUM(CASE WHEN gmv<0 THEN 1 ELSE 0 END) negative_delivered_gmv
FROM #m1_analysis WHERE status='DELIVERED';
-- Check dimensions without multiplying fact rows. All values expected zero for v1.1.
SELECT
 SUM(CASE WHEN c.found IS NULL THEN 1 ELSE 0 END) missing_customer,
 SUM(CASE WHEN s.found IS NULL THEN 1 ELSE 0 END) missing_store,
 SUM(CASE WHEN r.found IS NULL THEN 1 ELSE 0 END) missing_rider,
 SUM(CASE WHEN h.found IS NULL THEN 1 ELSE 0 END) missing_hour_cost,
 SUM(CASE WHEN sc.found IS NULL THEN 1 ELSE 0 END) store_city_mismatch
FROM #m1_analysis o
OUTER APPLY (SELECT TOP(1) 1 found FROM dbo.customers c WHERE c.customer_id=o.customer_id) c
OUTER APPLY (SELECT TOP(1) 1 found FROM dbo.stores s WHERE s.store_id=o.store_id) s
OUTER APPLY (SELECT TOP(1) 1 found FROM dbo.riders r WHERE r.rider_id=o.rider_id) r
OUTER APPLY (SELECT TOP(1) 1 found FROM dbo.cost_rider_by_hour h WHERE h.hour=o.order_hour) h
OUTER APPLY (SELECT TOP(1) 1 found FROM dbo.stores sc WHERE sc.store_id=o.store_id AND sc.city=o.city) sc
WHERE o.status='DELIVERED';
SELECT 'customers' dimension, COUNT(*) AS row_count,COUNT(DISTINCT customer_id) unique_keys FROM dbo.customers
UNION ALL SELECT 'stores',COUNT(*),COUNT(DISTINCT store_id) FROM dbo.stores
UNION ALL SELECT 'riders',COUNT(*),COUNT(DISTINCT rider_id) FROM dbo.riders
UNION ALL SELECT 'cost_rider_by_hour',COUNT(*),COUNT(DISTINCT hour) FROM dbo.cost_rider_by_hour
UNION ALL SELECT 'experiment_assignment',COUNT(*),COUNT(DISTINCT customer_id) FROM dbo.experiment_assignment;
-- Refunds are not sales; keep IDs separate, link original delivered cohort.
SELECT COUNT(*) refund_rows,COUNT(d.order_id) matched_refunds,
 COUNT(*)-COUNT(d.order_id) unmatched_refunds,SUM(-r.gmv) refunded_gmv
FROM #m1_analysis r LEFT JOIN #m1_analysis d
 ON RIGHT(r.order_id,2)='-R' AND LEFT(r.order_id,LEN(r.order_id)-2)=d.order_id
 AND d.status='DELIVERED'
WHERE r.status='REFUNDED';

-- M1.4 Compare existing legitimate tables WITHOUT modifying them.
IF OBJECT_ID('dbo.Orders_standardized','U') IS NOT NULL
 SELECT 'dbo.Orders_standardized' table_name,COUNT(*) AS row_count,COUNT(DISTINCT order_id) unique_ids FROM dbo.Orders_standardized;
IF OBJECT_ID('dbo.Orders_Deduplicated','U') IS NOT NULL
 SELECT 'dbo.Orders_Deduplicated' table_name,COUNT(*) AS row_count,COUNT(DISTINCT order_id) unique_ids FROM dbo.Orders_Deduplicated;
IF OBJECT_ID('dbo.Orders_Analysis','U') IS NOT NULL
 SELECT 'dbo.Orders_Analysis' table_name,COUNT(*) AS row_count,COUNT(DISTINCT order_id) unique_ids FROM dbo.Orders_Analysis;

-- Fresh database option, explicit opt-in only; never replace existing objects.
IF @CreateMissingCleanTables=1
BEGIN
 IF OBJECT_ID('dbo.Orders_standardized') IS NOT NULL OR OBJECT_ID('dbo.Orders_Deduplicated') IS NOT NULL
       OR OBJECT_ID('dbo.Orders_Analysis') IS NOT NULL
    THROW 50004,'Existing dbo objects detected; creation stopped. Keep verified tables.',1;
 SELECT * INTO dbo.Orders_standardized FROM #m1_standardized;
 SELECT * INTO dbo.Orders_Deduplicated FROM #m1_dedup;
 SELECT * INTO dbo.Orders_Analysis FROM #m1_analysis;
END;
