-- Original project-owner Power BI view, exported from SSMS. On an existing database do not rerun CREATE VIEW.
USE [Zippto_Night_Owl]
GO

/****** Object:  View [dbo].[vw_M5_Dashboard_Orders]    Script Date: 25/12/2026 9:53:25 pm ******/
SET ANSI_NULLS ON
GO

SET QUOTED_IDENTIFIER ON
GO


CREATE   VIEW [dbo].[vw_M5_Dashboard_Orders]
AS

WITH Launch AS
(
    SELECT MIN(assigned_at) AS launch_date
    FROM dbo.Experiment_Assignment
),

Refunds AS
(
    SELECT
        LEFT(order_id, LEN(order_id) - 2) AS original_order_id,
        SUM(-gmv) AS refund_amount
    FROM dbo.Orders_Analysis
    WHERE status = 'Refunded'
      AND is_test = 'False'
      AND rn = 1
      AND RIGHT(order_id, 2) = '-R'
    GROUP BY LEFT(order_id, LEN(order_id) - 2)
),

Delivered AS
(
    SELECT *
    FROM dbo.Orders_Analysis
    WHERE status = 'Delivered'
      AND is_test = 'False'
      AND rn = 1
),

Base AS
(
    SELECT
        o.order_id,
        o.customer_id,
        o.store_id,
        o.city,
        o.business_date,
        o.order_hour,
        o.day_period,

        o.gmv,
        o.discount,
        o.delivery_fee,

        o.promised_minutes,
        o.delivered_minutes,

        COALESCE(a.experiment_group, 'Unassigned')
            AS experiment_group,

        s.night_enabled,

        COALESCE(c.rider_cost_per_order, 0)
            AS rider_cost,

        COALESCE(r.refund_amount, 0)
            AS refund_amount,

        l.launch_date,

        SUM(
            CASE
                WHEN o.order_hour BETWEEN 0 AND 3
                 AND o.business_date >= l.launch_date
                 AND s.night_enabled = 1
                THEN 1 ELSE 0
            END
        ) OVER (
            PARTITION BY o.store_id, o.business_date
        ) AS night_orders_per_store_date

    FROM Delivered o

    CROSS JOIN Launch l

    LEFT JOIN dbo.Experiment_Assignment a
        ON o.customer_id = a.customer_id

    LEFT JOIN dbo.Stores s
        ON o.store_id = s.store_id

    LEFT JOIN dbo.Cost_Rider_by_Hour c
        ON o.order_hour = c.hour

    LEFT JOIN Refunds r
        ON o.order_id = r.original_order_id
)

SELECT
    order_id,
    customer_id,
    store_id,
    city,
    experiment_group,

    business_date,
    order_hour,
    day_period,

    CASE
        WHEN order_hour BETWEEN 0 AND 3 THEN '00-03 Night'
        WHEN order_hour BETWEEN 4 AND 7 THEN '04-07'
        WHEN order_hour BETWEEN 8 AND 11 THEN '08-11'
        WHEN order_hour BETWEEN 12 AND 15 THEN '12-15'
        WHEN order_hour BETWEEN 16 AND 19 THEN '16-19'
        ELSE '20-23'
    END AS hour_band,

    CASE
        WHEN business_date < launch_date THEN 'Pre-launch'
        ELSE 'Week ' + CAST(
            DATEDIFF(DAY, launch_date, business_date) / 7 + 1
            AS VARCHAR(10)
        )
    END AS experiment_week,

    CASE
        WHEN business_date < launch_date THEN 0
        ELSE DATEDIFF(DAY, launch_date, business_date) / 7 + 1
    END AS experiment_week_number,

    gmv,
    discount,
    delivery_fee,
    rider_cost,
    refund_amount,

    CAST(
        0.22 * (gmv - discount)
        + delivery_fee
        - rider_cost
        - 7.0
        - 0.22 * refund_amount
        AS FLOAT
    ) AS variable_contribution,

    CASE
        WHEN order_hour BETWEEN 0 AND 3
         AND business_date >= launch_date
         AND night_enabled = 1
         AND night_orders_per_store_date > 0
        THEN 2300.0 / night_orders_per_store_date
        ELSE 0
    END AS allocated_store_cost,

    CASE
        WHEN promised_minutes IS NOT NULL
         AND delivered_minutes IS NOT NULL
        THEN 1 ELSE 0
    END AS on_time_eligible,

    CASE
        WHEN promised_minutes IS NULL
          OR delivered_minutes IS NULL
        THEN NULL
        WHEN delivered_minutes <= promised_minutes
        THEN 1 ELSE 0
    END AS on_time_flag,

    night_enabled

FROM Base;

GO


