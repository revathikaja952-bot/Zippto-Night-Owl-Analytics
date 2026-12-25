# M1 — Data cleaning and validation

The SQL file SQL/01_Data_Cleaning.sql uses the exact existing dbo schema. Its default mode only creates temporary tables for checks, and **does not drop or replace your existing tables**. This is a reproducible equivalent of the cleaning approach, not a claim that it is the original historical file. The independent CSV audit reproduced these counts.

## Cleaning decisions

| Issue | Rows affected / count | Fix |
|---|---:|---|
| Mixed UTC and IST | 102,224 UTC; 238,025 IST | Convert legacy_pos UTC +330 minutes; preserve app IST |
| Inconsistent city spelling, case, spaces | 102,359 raw | Normalize to Bengaluru, Gurugram, Hyderabad, Mumbai |
| Duplicate IDs | 3,702 groups; 7,404 rows involved | Compare normalized payload; retain one row per order ID, prefer app; **3,702 rows removed** |
| Identical raw records | 1,133 excess exact full-row duplicates | Subset of duplicate-ID issue; do not subtract twice |
| Test orders | 917 raw; 900 after dedup | Exclude flagged rows after dedup (870 delivered, 30 cancelled) |
| Blank promo code | 280,899 raw | Leave blank/null as no recorded promotion |
| Missing delivery duration | 18,921 raw; 0 delivered clean rows | Do not impute zero; filter delivered for on-time KPI |
| Refund records | 10,005 clean; all matched | Keep negative refund rows separate and match -R to original delivered ID; use magnitude and original cohort |
| Cancelled records | 8,661 clean | Retain for audit, exclude from delivered KPI fact |
| Refund transaction outside order cohort | 33 cross launch; 36 on/after 23 Nov | Attribute using original delivered IST date |

## Row reconciliation

| Stage | Rows |
|---|---:|
| Raw dbo.orders | 340,249 |
| After removing 3,702 excess rows | 336,547 |
| After removing 900 test orders | 335,647 |
| Delivered analytical population | 316,981 |
| Cancelled (retained for audit) | 8,661 |
| Refunded (retained for linkage) | 10,005 |

Clean statuses sum to 335,647. No normalized duplicate conflicts, unmatched refunds or missing delivery duration within delivered orders. Refund amount ₹3,374,553.45 all 16 weeks. All delivered dimension keys resolve and store city agrees. The counts and key checks are reproduced by SQL/01_Data_Cleaning.sql and summarized in this document and report.pdf.

## Existing tables

- dbo.orders — raw records, unchanged.
- dbo.Orders_standardized — normalized timestamps/cities; compare existing counts rather than overwrite.
- dbo.Orders_Deduplicated — one record per order ID.
- dbo.Orders_Analysis — non-test data with business_date, order_hour, day_period, experiment_period; retains all statuses.
- dbo.customers, dbo.stores, dbo.riders, dbo.experiment_assignment, dbo.cost_rider_by_hour — dimension/reference tables.
- dbo.vw_M5_Dashboard_Orders — delivered-only dashboard view; retain existing verified definition.

Night classification is based on converted IST hour 0–3. Study is 03 Aug–22 Nov inclusive; experiment starts 28 Sep. The refund tail must never increase the operating calendar.
