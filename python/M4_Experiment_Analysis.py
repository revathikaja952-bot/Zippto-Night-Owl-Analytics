# M4: original user SQL Server experiment workflow, with final cohort and inference corrections.
# Primary experiment policy outcome: variable contribution per assigned customer;
# refund-adjusted version and allocated fixed cost reported distinctly.
import os
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest
import numpy as np
import pyodbc
import pandas as pd

# Windows integrated authentication. Do not commit local machine names, credentials, or connection strings.
SERVER = os.environ.get("ZIPTO_SQL_SERVER") or input("SQL Server name (from SSMS): ").strip()
DATABASE = os.environ.get("ZIPTO_SQL_DATABASE", "Zippto_Night_Owl")
DRIVER = os.environ.get("ZIPTO_ODBC_DRIVER", "ODBC Driver 17 for SQL Server")
# Local development SQL Server with self-signed certificate; use a trusted certificate on remote servers.
CONNECTION_STRING = (
    f"DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE={DATABASE};"
    "Trusted_Connection=yes;TrustServerCertificate=yes;"
)

# Connect to SQL Server
conn = pyodbc.connect(CONNECTION_STRING)

print("Connected to SQL Server successfully!")

# Read experiment assignment data
assignment = pd.read_sql(
    "SELECT customer_id AS customer_id, experiment_group AS experiment_group FROM dbo.experiment_assignment",
    conn
)

assert assignment["customer_id"].is_unique and assignment["customer_id"].notna().all()
assert set(assignment["experiment_group"]) == {"control", "free_delivery"}
print("Total assigned users:", len(assignment)) 



# M4 - Step 1: Experiment group counts

group_counts = (
    assignment.groupby("experiment_group")["customer_id"]
    .nunique()
    .reset_index(name="assigned_users")
)

print("\nExperiment Group Counts:")
print(group_counts)

print("\nTotal unique assigned users:",
      assignment["customer_id"].nunique())


    # M4 - Step 2: Pre-experiment activity

pre_orders = pd.read_sql("""
    SELECT
        customer_id,
        COUNT(*) AS pre_orders,
        SUM(gmv) AS pre_gmv
    FROM dbo.Orders_Analysis
    WHERE UPPER(status) = 'DELIVERED'
      AND LOWER(CONVERT(varchar(10),is_test)) IN ('false','0')
      AND business_date >= '2026-08-03'
      AND business_date < '2026-09-28'
    GROUP BY customer_id
""", conn)

# Include all 42,000 assigned users
baseline = assignment.merge(
    pre_orders,
    on="customer_id",
    how="left"
)

baseline[["pre_orders", "pre_gmv"]] = (
    baseline[["pre_orders", "pre_gmv"]].fillna(0)
)

# Compare baseline activity by experiment group
balance = baseline.groupby("experiment_group").agg(
    assigned_users=("customer_id", "nunique"),
    users_with_pre_orders=("pre_orders", lambda x: (x > 0).sum()),
    avg_pre_orders=("pre_orders", "mean"),
    avg_pre_gmv=("pre_gmv", "mean")
).reset_index()

print("\nPre-Experiment Balance:")
print(balance.round(2))

# M4 - Step 3: Post-launch night orders

night_orders = pd.read_sql("""
    SELECT
        customer_id,
        COUNT(*) AS night_orders,
        SUM(gmv) AS night_gmv,
        AVG(gmv) AS night_aov
    FROM dbo.Orders_Analysis
    WHERE UPPER(status) = 'DELIVERED'
      AND LOWER(CONVERT(varchar(10),is_test)) IN ('false','0')
      AND business_date >= '2026-09-28'
      AND business_date < '2026-11-23'
      AND order_hour >= 0
      AND order_hour < 4
    GROUP BY customer_id
""", conn)

# Include users with zero night orders
experiment_data = assignment.merge(
    night_orders,
    on="customer_id",
    how="left"
)

experiment_data[
    ["night_orders", "night_gmv"]
] = experiment_data[
    ["night_orders", "night_gmv"]
].fillna(0)

print("\nPost-launch Night Order Results:")
print(
    experiment_data.groupby("experiment_group").agg(
        assigned_users=("customer_id", "nunique"),
        users_with_night_orders=("night_orders", lambda x: (x > 0).sum()),
        total_night_orders=("night_orders", "sum"),
        avg_orders_per_user=("night_orders", "mean")
    ).round(3)
)


# M4 - Step 4: Conversion and frequency lift

summary = experiment_data.groupby("experiment_group").agg(
    assigned_users=("customer_id", "nunique"),
    converted_users=("night_orders", lambda x: (x > 0).sum()),
    total_night_orders=("night_orders", "sum")
)

summary["conversion_rate"] = (
    summary["converted_users"] / summary["assigned_users"]
)

summary["orders_per_user"] = (
    summary["total_night_orders"] / summary["assigned_users"]
)

print("\nExperiment Performance:")
print(summary.round(4))

control = summary.loc["control"]
treatment = summary.loc["free_delivery"]

conversion_lift = (
    treatment["conversion_rate"] / control["conversion_rate"] - 1
) * 100

frequency_lift = (
    treatment["orders_per_user"] / control["orders_per_user"] - 1
) * 100

print(f"\nConversion lift: {conversion_lift:.2f}%")
print(f"Order frequency lift: {frequency_lift:.2f}%")



# M4 - Step 5: Statistical significance

control_data = experiment_data[
    experiment_data["experiment_group"] == "control"
]

treatment_data = experiment_data[
    experiment_data["experiment_group"] == "free_delivery"
]

# 1. Conversion rate: two-proportion z-test
converted = [
    (treatment_data["night_orders"] > 0).sum(),
    (control_data["night_orders"] > 0).sum()
]

sample_sizes = [
    len(treatment_data),
    len(control_data)
]

z_stat, conversion_p = proportions_ztest(
    converted, sample_sizes
)

# 95% confidence interval for conversion-rate difference
p_t = converted[0] / sample_sizes[0]
p_c = converted[1] / sample_sizes[1]

conversion_diff = p_t - p_c

conversion_se = np.sqrt(
    p_t * (1 - p_t) / sample_sizes[0]
    + p_c * (1 - p_c) / sample_sizes[1]
)

conversion_ci = (
    conversion_diff - 1.96 * conversion_se,
    conversion_diff + 1.96 * conversion_se
)

# 2. Order frequency: Welch's t-test
control_orders = control_data["night_orders"].astype(float)
treatment_orders = treatment_data["night_orders"].astype(float)

t_stat, frequency_p = stats.ttest_ind(
    treatment_orders,
    control_orders,
    equal_var=False
)

mean_diff = treatment_orders.mean() - control_orders.mean()

n_t = len(treatment_orders)
n_c = len(control_orders)

var_t = treatment_orders.var(ddof=1)
var_c = control_orders.var(ddof=1)

se_diff = np.sqrt(var_t / n_t + var_c / n_c)

df = (var_t / n_t + var_c / n_c) ** 2 / (
    (var_t / n_t) ** 2 / (n_t - 1)
    + (var_c / n_c) ** 2 / (n_c - 1)
)

critical_t = stats.t.ppf(0.975, df)

frequency_ci = (
    mean_diff - critical_t * se_diff,
    mean_diff + critical_t * se_diff
)

print("\nStatistical Test Results")

print("\nConversion:")
print("Z-statistic:", round(z_stat, 4))
print("P-value:", round(conversion_p, 6))
print("95% CI:", tuple(round(x * 100, 4) for x in conversion_ci),
      "percentage points")

print("\nOrders per assigned user:")
print("T-statistic:", round(t_stat, 4))
print("P-value:", round(frequency_p, 6))
print("95% CI:", tuple(round(x, 4) for x in frequency_ci))


# M4 - Step 6: Order-weighted Average Order Value

aov_summary = experiment_data.groupby("experiment_group").agg(
    total_orders=("night_orders", "sum"),
    total_gmv=("night_gmv", "sum")
)

aov_summary["AOV"] = (
    aov_summary["total_gmv"] / aov_summary["total_orders"]
)

print("\nOrder-weighted Average Order Value:")
print(aov_summary.round(2))

# M4 - Step 7: AOV statistical test

aov_users = experiment_data[
    experiment_data["night_orders"] > 0
].copy()

aov_users["customer_aov"] = (
    aov_users["night_gmv"] / aov_users["night_orders"]
)

control_aov = aov_users.loc[
    aov_users["experiment_group"] == "control",
    "customer_aov"
]

treatment_aov = aov_users.loc[
    aov_users["experiment_group"] == "free_delivery",
    "customer_aov"
]

aov_t, aov_p = stats.ttest_ind(
    treatment_aov,
    control_aov,
    equal_var=False
)

print("\nBuyer-level unweighted AOV Welch test (secondary estimand)")
print("T-statistic:", round(aov_t, 4))
print("P-value:", aov_p)
print("Mean AOV difference:", round(
    treatment_aov.mean() - control_aov.mean(), 2
))


# Order-weighted AOV inference: ratio-of-totals with randomized customer as independent unit.
# Zero-order users contribute zero numerator and denominator.
def cluster_ratio(group):
    numerator = group["night_gmv"].astype(float)
    denominator = group["night_orders"].astype(float)
    ratio = numerator.sum() / denominator.sum()
    influence = (numerator - ratio * denominator) / denominator.mean()
    return ratio, influence.var(ddof=1) / len(group)

aov_treat, aov_treat_variance = cluster_ratio(treatment_data)
aov_control, aov_control_variance = cluster_ratio(control_data)
aov_delta = aov_treat - aov_control
aov_se = np.sqrt(aov_treat_variance + aov_control_variance)
print("\nORDER-WEIGHTED AOV: CUSTOMER-CLUSTER DELTA TEST")
print(f"Difference INR {aov_delta:.4f}, 95% CI [{aov_delta-1.96*aov_se:.4f}, {aov_delta+1.96*aov_se:.4f}], p={2*stats.norm.sf(abs(aov_delta/aov_se)):.6f}")
# Equal-allocation sample ratio check.
print("Sample ratio mismatch p:", stats.chisquare(group_counts["assigned_users"]).pvalue)

# M4 - Step 8: Validate delivery fee by experiment group

fee_data = pd.read_sql("""
    SELECT
        a.Experiment_group,
        COUNT(*) AS total_orders,
        SUM(o.delivery_fee) AS total_delivery_fee,
        AVG(o.delivery_fee) AS avg_delivery_fee,
        SUM(CASE WHEN o.delivery_fee = 0 THEN 1 ELSE 0 END)
            AS zero_fee_orders
    FROM dbo.experiment_assignment a
    INNER JOIN dbo.Orders_Analysis o
        ON a.Customer_id = o.customer_id
    WHERE UPPER(o.status) = 'DELIVERED'
      AND LOWER(CONVERT(varchar(10),o.is_test)) IN ('false','0')
      AND o.business_date >= '2026-09-28'
      AND o.business_date < '2026-11-23'
      AND o.order_hour >= 0
      AND o.order_hour < 4
    GROUP BY a.Experiment_group
""", conn)

fee_data["zero_fee_percentage"] = (
    fee_data["zero_fee_orders"] / fee_data["total_orders"] * 100
)

print("\nDelivery Fee Validation:")
print(fee_data.round(2))


# M4 - Step 9: Retrieve experiment order economics

margin_query = """
WITH Refunds AS (
    SELECT
        LEFT(order_id, LEN(order_id) - 2) AS original_order_id,
        SUM(-gmv) AS refund_amount
    FROM dbo.Orders_Analysis
    WHERE UPPER(status) = 'REFUNDED' AND RIGHT(order_id,2)='-R'
      AND LOWER(CONVERT(varchar(10),is_test)) IN ('false','0')
    GROUP BY LEFT(order_id, LEN(order_id) - 2)
),
NightOrders AS (
    SELECT
        a.customer_id,
        a.experiment_group,
        o.order_id,
        o.store_id,
        o.business_date,
        o.gmv,
        o.discount,
        o.delivery_fee,
        o.order_hour,
        COALESCE(r.refund_amount, 0) AS refund_amount,
        c.Rider_cost_per_order AS rider_cost,
        COUNT(*) OVER (
            PARTITION BY o.store_id, o.business_date
        ) AS store_night_orders,
        s.Night_enabled
    FROM dbo.experiment_assignment a
    INNER JOIN dbo.Orders_Analysis o
        ON a.customer_id = o.customer_id
    INNER JOIN dbo.cost_rider_by_hour c
        ON o.order_hour = c.[Hour]
    INNER JOIN dbo.stores s
        ON o.store_id = s.Store_id
    LEFT JOIN Refunds r
        ON o.order_id = r.original_order_id
    WHERE UPPER(o.status) = 'DELIVERED'
      AND LOWER(CONVERT(varchar(10),o.is_test)) IN ('false','0')
      AND o.business_date >= '2026-09-28'
      AND o.business_date < '2026-11-23'
      AND o.order_hour >= 0
      AND o.order_hour < 4
)
SELECT
    *,
    0.22 * (gmv - discount)
        + delivery_fee
        - rider_cost
        - 7.0
        - 0.22 * refund_amount AS variable_contribution,

    CASE
        WHEN LOWER(CONVERT(varchar(10),Night_enabled)) IN ('true','1')
        THEN 2300.0 / NULLIF(store_night_orders, 0)
        ELSE 0
    END AS allocated_store_cost

FROM NightOrders;
"""

margin_orders = pd.read_sql(margin_query, conn)

print("\nExperiment Order Economics:")
print("Total delivered night orders:", len(margin_orders))
print("Total refund-adjusted variable contribution:",
      round(margin_orders["variable_contribution"].sum(), 2))
print("Total allocated active store cost:",
      round(margin_orders["allocated_store_cost"].sum(), 2))
assert margin_orders["order_id"].is_unique
assert np.isclose(margin_orders["allocated_store_cost"].sum(), 2060800, atol=0.01), "Check active/empty store-night coverage against M2 calendar"
# Cost-sheet base = adjusted variable contribution plus merchandise refund impact.
margin_orders["base_variable_contribution"] = margin_orders["variable_contribution"] + 0.22 * margin_orders["refund_amount"]


# ==========================================
# STEP 9: CUSTOMER-LEVEL CONTRIBUTION ANALYSIS
# ==========================================

# Get all assigned customers
customers = pd.read_sql("""
    SELECT
        customer_id AS Customer_id,
        experiment_group AS Experiment_group
    FROM dbo.experiment_assignment
""", conn)

# Calculate contribution for each customer
customer_margin = (
    margin_orders
    .groupby("customer_id", as_index=False)
    .agg(
        total_orders=("order_id", "count"),
        total_variable_contribution=("variable_contribution", "sum"),
        total_base_variable_contribution=("base_variable_contribution", "sum"),
        total_allocated_store_cost=("allocated_store_cost", "sum")
    )
)

# Include customers with zero night orders
customer_results = customers.merge(
    customer_margin,
    left_on="Customer_id",
    right_on="customer_id",
    how="left"
)

# Replace missing order metrics with zero
customer_results[
    ["total_orders", "total_variable_contribution",
     "total_base_variable_contribution", "total_allocated_store_cost"]
] = customer_results[
    ["total_orders", "total_variable_contribution",
     "total_base_variable_contribution", "total_allocated_store_cost"]
].fillna(0)

# Calculate fully loaded contribution
customer_results["fully_loaded_contribution"] = (
    customer_results["total_variable_contribution"]
    - customer_results["total_allocated_store_cost"]
)

customer_results["base_fully_loaded_contribution"] = customer_results["total_base_variable_contribution"] - customer_results["total_allocated_store_cost"]

# Group-level summary
group_summary = (
    customer_results
    .groupby("Experiment_group")
    .agg(
        assigned_users=("Customer_id", "nunique"),
        customers_with_orders=("total_orders", lambda x: (x > 0).sum()),
        total_orders=("total_orders", "sum"),
        avg_orders_per_user=("total_orders", "mean"),
        total_variable_contribution=("total_variable_contribution", "sum"),
        avg_refund_adjusted_variable_per_user=("total_variable_contribution", "mean"),
        avg_base_variable_per_user=("total_base_variable_contribution", "mean"),
        total_allocated_store_cost=("total_allocated_store_cost", "sum"),
        avg_refund_adjusted_fully_loaded_per_user=("fully_loaded_contribution", "mean"),
        avg_base_fully_loaded_per_user=("base_fully_loaded_contribution", "mean")
    )
    .reset_index()
)

print("\nCUSTOMER-LEVEL EXPERIMENT RESULTS:")
print(group_summary.to_string(index=False))

print("\nCUSTOMER COUNT VALIDATION:")
print("Total assigned customers:", len(customer_results))
print("Unique assigned customers:", customer_results["Customer_id"].nunique())


# ==========================================
# STEP 10: CONTRIBUTION MARGIN SIGNIFICANCE
# ==========================================

import numpy as np
from scipy import stats

control = customer_results.loc[
    customer_results["Experiment_group"] == "control",
    "total_variable_contribution"
]

treatment = customer_results.loc[
    customer_results["Experiment_group"] == "free_delivery",
    "total_variable_contribution"
]

# Welch's t-test
t_stat, p_value = stats.ttest_ind(
    treatment,
    control,
    equal_var=False
)

# Difference: Treatment - Control
mean_difference = treatment.mean() - control.mean()

# Welch confidence interval
n_t = len(treatment)
n_c = len(control)

var_t = treatment.var(ddof=1)
var_c = control.var(ddof=1)

se = np.sqrt(var_t / n_t + var_c / n_c)

df = (
    (var_t / n_t + var_c / n_c) ** 2
    / (
        (var_t / n_t) ** 2 / (n_t - 1)
        + (var_c / n_c) ** 2 / (n_c - 1)
    )
)

critical_value = stats.t.ppf(0.975, df)

ci_lower = mean_difference - critical_value * se
ci_upper = mean_difference + critical_value * se

print("\nREFUND-ADJUSTED VARIABLE CONTRIBUTION PER USER - WELCH TEST")
print(f"Control mean: ₹{control.mean():.2f}")
print(f"Treatment mean: ₹{treatment.mean():.2f}")
print(f"Mean difference (Treatment - Control): ₹{mean_difference:.2f}")
print(f"T-statistic: {t_stat:.4f}")
print(f"P-value: {p_value:.10f}")
print(f"95% Confidence Interval: ₹{ci_lower:.2f} to ₹{ci_upper:.2f}")

if p_value < 0.05:
    print("Result: Statistically significant difference")
else:
    print("Result: No statistically significant difference")

    # ==========================================
# STEP 11: WEEKLY NOVELTY ANALYSIS
# ==========================================

# Convert business_date to datetime
margin_orders["business_date"] = pd.to_datetime(
    margin_orders["business_date"]
)

# Experiment launch date
launch_date = pd.Timestamp("2026-09-28")

# Create experiment week number
margin_orders["experiment_week"] = (
    (margin_orders["business_date"] - launch_date).dt.days // 7
) + 1

# Keep post-launch experiment orders only
weekly_orders = margin_orders[
    (margin_orders["business_date"] >= launch_date) & (margin_orders["business_date"] < pd.Timestamp("2026-11-23"))
].copy()

# Aggregate orders and contribution at customer-week level
weekly_customer = (
    weekly_orders
    .groupby(
        ["customer_id", "experiment_group", "experiment_week"],
        as_index=False
    )
    .agg(
        weekly_orders=("order_id", "count"),
        weekly_variable_contribution=("variable_contribution", "sum")
    )
)

# Create all customer-week combinations
weeks = pd.DataFrame({
    "experiment_week": range(1, 9)
})

customers["key"] = 1
weeks["key"] = 1

customer_weeks = customers.merge(weeks, on="key").drop(
    columns="key"
)

# Merge actual weekly activity
customer_weeks = customer_weeks.merge(
    weekly_customer,
    left_on=["Customer_id", "Experiment_group", "experiment_week"],
    right_on=["customer_id", "experiment_group", "experiment_week"],
    how="left"
)

# Fill zero-order customer-weeks
customer_weeks[
    ["weekly_orders", "weekly_variable_contribution"]
] = customer_weeks[
    ["weekly_orders", "weekly_variable_contribution"]
].fillna(0)

# Weekly group summary
weekly_summary = (
    customer_weeks
    .groupby(["experiment_week", "Experiment_group"])
    .agg(
        assigned_users=("Customer_id", "nunique"),
        customers_with_orders=("weekly_orders", lambda x: (x > 0).sum()),
        total_orders=("weekly_orders", "sum"),
        avg_orders_per_user=("weekly_orders", "mean"),
        total_variable_contribution=("weekly_variable_contribution", "sum"),
        avg_variable_contribution_per_user=(
            "weekly_variable_contribution", "mean"
        )
    )
    .reset_index()
)

print("\nWEEKLY EXPERIMENT RESULTS:")
print(weekly_summary.to_string(index=False))

print("\nWEEKLY CUSTOMER COUNT VALIDATION:")
print(
    customer_weeks.groupby("experiment_week")["Customer_id"]
    .nunique()
)


# ==========================================
# STEP 12: NOVELTY EFFECT SIGNIFICANCE TEST
# ==========================================

from scipy import stats
import numpy as np

week1 = customer_weeks[
    customer_weeks["experiment_week"] == 1
]

week8 = customer_weeks[
    customer_weeks["experiment_week"] == 8
]

# Week 1 order frequency
w1_control = week1.loc[
    week1["Experiment_group"] == "control", "weekly_orders"
]

w1_treatment = week1.loc[
    week1["Experiment_group"] == "free_delivery", "weekly_orders"
]

# Week 8 order frequency
w8_control = week8.loc[
    week8["Experiment_group"] == "control", "weekly_orders"
]

w8_treatment = week8.loc[
    week8["Experiment_group"] == "free_delivery", "weekly_orders"
]

# Treatment effect in each week
effect_week1 = w1_treatment.mean() - w1_control.mean()
effect_week8 = w8_treatment.mean() - w8_control.mean()

# Difference between Week 8 and Week 1 treatment effects
novelty_change = effect_week8 - effect_week1

# Paired within-customer change: week 8 minus week 1; compare independent groups.
panel = customer_weeks.pivot(index=["Customer_id", "Experiment_group"],
                            columns="experiment_week", values="weekly_orders").reset_index()
assert len(panel) == len(assignment) and len(customer_weeks) == 8 * len(assignment)
panel["change_w8_w1"] = panel[8] - panel[1]
panel["early_minus_later"] = panel[1] - panel[list(range(2,9))].mean(axis=1)

def diff_welch(frame, metric):
    t = frame.loc[frame["Experiment_group"] == "free_delivery", metric].astype(float)
    c = frame.loc[frame["Experiment_group"] == "control", metric].astype(float)
    d = t.mean() - c.mean()
    a, b = t.var(ddof=1)/len(t), c.var(ddof=1)/len(c)
    se = np.sqrt(a+b)
    dof = (a+b)**2/(a*a/(len(t)-1)+b*b/(len(c)-1))
    q = stats.t.ppf(.975,dof)
    return d, d-q*se, d+q*se, stats.ttest_ind(t,c,equal_var=False).pvalue

print("\nNOVELTY EFFECT TEST (paired customer changes)")
print(f"Week 1 effect: {effect_week1:.6f}; Week 8 effect: {effect_week8:.6f}")
for metric in ["change_w8_w1", "early_minus_later"]:
    print(metric, "difference, 95% CI, p:", diff_welch(panel, metric))
print("Base variable contribution/user Welch result:",
      diff_welch(customer_results, "total_base_variable_contribution"))

# ==========================================
# STEP 13: RANDOMIZATION BALANCE CHECK
# ==========================================

print("\nRANDOMIZATION BALANCE TEST")

metrics = ["pre_orders", "pre_gmv"]

for metric in metrics:

    control_values = baseline.loc[
        baseline["experiment_group"] == "control",
        metric
    ]

    treatment_values = baseline.loc[
        baseline["experiment_group"] == "free_delivery",
        metric
    ]

    # Welch's t-test
    t_stat, p_value = stats.ttest_ind(
        treatment_values,
        control_values,
        equal_var=False
    )

    mean_difference = (
        treatment_values.mean() - control_values.mean()
    )

    # 95% confidence interval
    n_t = len(treatment_values)
    n_c = len(control_values)

    var_t = treatment_values.var(ddof=1)
    var_c = control_values.var(ddof=1)

    se = np.sqrt(var_t / n_t + var_c / n_c)

    df = (
        (var_t / n_t + var_c / n_c) ** 2
        / (
            (var_t / n_t) ** 2 / (n_t - 1)
            + (var_c / n_c) ** 2 / (n_c - 1)
        )
    )

    critical_t = stats.t.ppf(0.975, df)

    ci_lower = mean_difference - critical_t * se
    ci_upper = mean_difference + critical_t * se

    print(f"\nMetric: {metric}")
    print(f"Control mean: {control_values.mean():.2f}")
    print(f"Treatment mean: {treatment_values.mean():.2f}")
    print(f"Mean difference: {mean_difference:.2f}")
    print(f"T-statistic: {t_stat:.4f}")
    print(f"P-value: {p_value:.6f}")
    print(f"95% CI: {ci_lower:.2f} to {ci_upper:.2f}")

    if p_value < 0.05:
        print("Result: Significant baseline difference")
    else:
        print("Result: No significant baseline difference")


        # ==========================================
# STEP 14: FULL 8-WEEK TREATMENT EFFECT TEST
# ==========================================

import statsmodels.api as sm
import statsmodels.formula.api as smf

# Prepare weekly customer data
gee_data = customer_weeks.copy()

# Treatment indicator: 1 = Free Delivery, 0 = Control
gee_data["treatment"] = (
    gee_data["Experiment_group"] == "free_delivery"
).astype(int)

# Make week categorical
gee_data["experiment_week"] = gee_data[
    "experiment_week"
].astype("category")

# Fit GEE model with customer-level clustering
gee_model = smf.gee(
    formula="weekly_orders ~ C(experiment_week) * treatment",
    groups="Customer_id",
    data=gee_data,
    family=sm.families.Gaussian(),
    cov_struct=sm.cov_struct.Exchangeable()
)

gee_result = gee_model.fit()

print("\nFULL 8-WEEK TREATMENT EFFECT MODEL")
print(gee_result.summary())

# Joint test: Are all treatment-by-week interaction effects zero?
interaction_names = [
    name for name in gee_result.params.index
    if ":" in name and "treatment" in name
]

R = np.zeros((len(interaction_names), len(gee_result.params)))

for i, name in enumerate(interaction_names):
    R[i, list(gee_result.params.index).index(name)] = 1

interaction_test = gee_result.wald_test(R)

print("\nTREATMENT x WEEK INTERACTION TEST")
print("Interaction terms tested:", len(interaction_names))
print("Wald statistic:", float(np.asarray(interaction_test.statistic).squeeze()))
print("P-value:", float(np.asarray(interaction_test.pvalue).squeeze()))

if interaction_test.pvalue < 0.05:
    print("Result: Treatment effect changed significantly across weeks.")
else:
    print("Result: No statistically significant evidence of a changing treatment effect.")


# Final supplementary checks used in the report (AI-assisted additions, verify locally).
# Keep the original user's analysis and GEE; no second Python script required.
demographics = pd.read_sql("SELECT customer_id,city,signup_date FROM dbo.customers", conn)
balance_full = baseline.merge(demographics, on="customer_id", how="left", validate="one_to_one")
balance_full["tenure_days"] = (pd.Timestamp("2026-09-28") - pd.to_datetime(balance_full["signup_date"])).dt.days
print("City randomization balance p:",
      stats.chi2_contingency(pd.crosstab(balance_full["experiment_group"], balance_full["city"])).pvalue)
for metric in ("pre_orders", "pre_gmv", "tenure_days"):
    t = balance_full.loc[balance_full.experiment_group == "free_delivery", metric].astype(float)
    c = balance_full.loc[balance_full.experiment_group == "control", metric].astype(float)
    smd = (t.mean()-c.mean()) / np.sqrt((t.var(ddof=1)+c.var(ddof=1))/2)
    print("Baseline", metric, "standardized difference:", smd,
          "Welch p:", stats.ttest_ind(t,c,equal_var=False).pvalue)

day_orders = pd.read_sql("""
 SELECT customer_id, COUNT(*) AS day_orders
 FROM dbo.vw_M5_Dashboard_Orders
 WHERE day_period='Day' AND business_date>='20260928' AND business_date<'20261123'
 GROUP BY customer_id
 """, conn)
day_itt = assignment.merge(day_orders, on="customer_id", how="left", validate="one_to_one")
day_itt["day_orders"] = day_itt["day_orders"].fillna(0)
day_itt = day_itt.rename(columns={"experiment_group":"Experiment_group"})
print("Day orders/assigned user group means:", day_itt.groupby("Experiment_group").day_orders.mean())
print("Day frequency difference, 95% CI, p:", diff_welch(day_itt,"day_orders"))
for metric in ("base_fully_loaded_contribution", "fully_loaded_contribution"):
    print(metric, "difference, 95% CI, p:", diff_welch(customer_results,metric))
for w, frame in customer_weeks.groupby("experiment_week"):
    print("Week",w,"frequency difference, pointwise 95% CI, p:",diff_welch(frame,"weekly_orders"))


# Ratio-of-totals contribution per order, clustered by the randomized customer.
# Shared fixed cost allocation is accounting attribution, not a causal store-cost effect.
for metric in ("total_base_variable_contribution","base_fully_loaded_contribution","total_variable_contribution"):
    ratios = {}
    for label, frame in customer_results.groupby("Experiment_group"):
        x, n = frame[metric].astype(float), frame["total_orders"].astype(float)
        ratio = x.sum()/n.sum()
        influence = (x-ratio*n)/n.mean()
        ratios[label] = (ratio,influence.var(ddof=1)/len(frame))
    t, c = ratios["free_delivery"], ratios["control"]
    delta = t[0]-c[0]
    se = np.sqrt(t[1]+c[1])
    print(metric, "per-order free/control:",t[0],c[0],
          "difference, 95% CI, p:",delta,delta-1.96*se,delta+1.96*se,
          2*stats.norm.sf(abs(delta/se)))

conn.close()
