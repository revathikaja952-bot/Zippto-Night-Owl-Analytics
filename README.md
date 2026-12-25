# Zippto Night Owl Analytics

### Delivery Performance | Unit Economics | A/B Experiment Analysis

**India AI Open 2026 — Round 2 | Data Analyst (Gen AI) — Build**

![SQL Server](https://img.shields.io/badge/SQL_Server-CC2927?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Power BI](https://img.shields.io/badge/Power_BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)

## 🔗 Project Links

| Deliverable | Access |
|---|---|
| Live Interactive Dashboard | [View Dashboard](https://zippto-night-owl-analytics-gsvz9nauqmju6u2thbb5pb.streamlit.app/) |
| Complete Analysis Report | [View Report](docs/report.pdf) |
| 12 Business Questions & Answers | [View Answers](outputs/answer_table.csv) |
| CFO Decision Memo | [View Memo](docs/CFO_memo.md) |
| AI Judgment & Validation | [View Documentation](docs/M7_AI_Judgment.md) |

## 📌 Project Overview

Zippto, a 10-minute grocery delivery platform, introduced midnight-to-4 AM delivery across four cities and waived night delivery fees for a randomized group of customers.

This project evaluates whether free midnight delivery creates sustainable business growth or reduces profitability.

The analysis combines data engineering, SQL-based business analytics, statistical experimentation and interactive business intelligence to support an evidence-based business decision.

## 🎯 Business Objectives

- Assess the profitability of midnight delivery operations.
- Compare daytime and nighttime delivery performance.
- Identify cities with the highest contribution losses.
- Evaluate customer conversion, frequency and repeat behaviour.
- Measure the impact of free delivery through A/B testing.
- Assess whether the initial demand uplift persists over time.
- Recommend sustainable delivery pricing and operational strategies.

## 📊 Dataset Overview

| Attribute | Details |
|---|---|
| Dataset | Zippto Night Owl v1.1 |
| Study Period | 03 August – 22 November 2026 |
| Total Duration | 16 weeks |
| Night Delivery Launch | 28 September 2026 |
| Experiment Duration | 8 weeks |
| Raw Order Records | 340,249 |
| Cleaned Delivered Orders | 316,981 |
| Experiment Participants | 42,000 |
| Cities | Bengaluru, Mumbai, Gurugram, Hyderabad |
| Night Delivery Window | 00:00–03:59 IST |

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| SQL Server / SSMS | Data cleaning, transformation, validation and business analysis |
| Python | Statistical analysis and experiment evaluation |
| Pandas & NumPy | Data processing and analytical calculations |
| SciPy & Statsmodels | Hypothesis testing, confidence intervals and statistical modelling |
| PyODBC | Python connectivity to SQL Server |
| Power BI | Original business intelligence dashboard |
| DAX | KPI calculations and analytical measures |
| Streamlit & Plotly | Public interactive dashboard and data-backed question answering |
| GitHub | Version control and project documentation |

## 🏗️ Analytical Workflow

```mermaid
flowchart TD
    A[Raw CSV Dataset] --> B[SQL Server]
    B --> C[Data Cleaning and Validation]
    C --> D[Standardized and Deduplicated Orders]
    D --> E[Orders Analysis]
    E --> F[Unit Economics and Business Questions]
    E --> G[Python A/B Experiment Analysis]
    E --> H[SQL Dashboard View]
    H --> I[Power BI Dashboard]
    A --> J[Validated Dashboard Aggregation]
    G --> J
    J --> K[Live Streamlit Dashboard]
    F --> L[Business Report and CFO Memo]
    G --> L
```

## 🧹 M1 — Data Quality and Cleaning

The data cleaning process addressed:

- Duplicate order records.
- Inconsistent city names.
- Mixed UTC and IST timestamps.
- Test transactions.
- Negative refund records and original-order linkage.
- Data type and missing-value validation.

### Data Quality Results

| Validation Stage | Records |
|---|---:|
| Raw order records | 340,249 |
| Excess duplicate rows removed | 3,702 |
| Records after deduplication | 336,547 |
| Test records removed | 900 |
| Cleaned non-test records | 335,647 |
| Final delivered orders | 316,981 |
| Raw UTC timestamp records | 102,224 |

Refund records were retained and linked to their original orders for financial analysis rather than counted as new delivered orders.

## 💰 M2 — Unit Economics

Contribution margin was calculated using the supplied cost-sheet definitions.

**Net Revenue**

    22% × (GMV − Discounts) + Delivery Fee

**Contribution Margin**

    Net Revenue − Rider Cost − Packaging Cost − Night Store Cost

Refund-adjusted contribution was evaluated separately as a sensitivity analysis.

### Post-Launch Day vs Night Performance

| Metric | Day | Night |
|---|---:|---:|
| Delivered Orders | 144,383 | 29,343 |
| Average Order Value | ₹575.30 | ₹475.08 |
| Contribution per Order | ₹97.17 | −₹21.52 |
| Refund-Adjusted Margin per Order | ₹94.88 | −₹24.36 |
| Refunded GMV % | 1.81% | 2.72% |
| On-Time Delivery | 66.58% | 80.31% |

### Night Contribution by City

| City | Night Orders | Contribution per Order |
|---|---:|---:|
| Bengaluru | 10,070 | −₹1.77 |
| Mumbai | 8,973 | −₹9.41 |
| Gurugram | 5,239 | −₹50.65 |
| Hyderabad | 5,061 | −₹52.14 |

All four cities generated negative fully loaded night contribution under the supplied cost assumptions.

## 📋 M3 — Business Questions

All 12 mandatory business questions are answered using SQL queries and corresponding result tables.

- [SQL Business Queries](SQL/02_Business_answers.sql)
- [Validated Answer Table](outputs/answer_table.csv)

## 🧪 M4 — A/B Experiment Analysis

The randomized experiment evaluated the impact of free midnight delivery on customer behaviour and profitability.

| Metric | Control | Free Delivery |
|---|---:|---:|
| Assigned Users | 20,902 | 21,098 |
| Night Orders | 13,589 | 15,754 |
| Night Orders per Assigned User | 0.6501 | 0.7467 |
| Night Conversion Rate | 21.18% | 21.53% |

### Key Experiment Findings

- Night order frequency increased by **14.85%**.
- The frequency uplift was statistically significant.
- Conversion and AOV changes were not statistically detectable.
- Variable contribution decreased by **₹12.48 per assigned user**.
- The initial treatment effect weakened over the experiment period.

The experiment uses an intention-to-treat approach, including assigned customers who placed no night orders.

## 📈 M5 — Interactive Dashboard

The original analytical dashboard was developed in Power BI using a SQL Server view and DAX measures.

A public Streamlit companion dashboard was deployed for evaluator access without requiring a Power BI organizational account.

### Dashboard Features

- Total delivered orders
- Gross and net GMV
- Average order value
- Contribution margin per order
- Night customer repeat rate
- On-time delivery percentage
- Weekly GMV trends
- Experiment group comparison
- Hour-band profitability analysis
- City-to-store drill-down

### Interactive Filters

- City
- Store
- Hour Band
- Study Week
- Experiment Group

**[Launch Interactive Dashboard](https://zippto-night-owl-analytics-gsvz9nauqmju6u2thbb5pb.streamlit.app/)**

## 📝 M6 — CFO Recommendation

**Do not expand unconditional free midnight delivery under the current operating model.**

Although free delivery increased night order frequency, the associated reduction in contribution and existing fixed operating costs make the current night delivery model unprofitable.

Recommended actions:

1. Test targeted delivery-fee incentives.
2. Evaluate minimum basket-value requirements.
3. Optimize night store operating costs.
4. Prioritize cities with stronger unit economics.
5. Monitor sustained customer retention and incremental profitability.

[Read the Complete CFO Memo](docs/CFO_memo.md)

## 🤖 M7 — AI Judgment and Validation

AI was used to assist with:

- SQL query development and troubleshooting.
- Data quality validation.
- Statistical methodology.
- DAX troubleshooting.
- Dashboard development and documentation.

AI-generated suggestions were reviewed against dataset definitions, SQL results and independent calculations.

One identified AI-assisted error was the inclusion of an additional day in the store-night cost calculation. The corrected analysis used 56 nights rather than 57, preventing an overstatement of ₹36,800 in total store operating costs.

[Read AI Judgment Documentation](docs/M7_AI_Judgment.md)

## 🚀 Bonus Analysis

- Daytime purchase behaviour of night customers.
- Four-week night demand forecast using a historical mean baseline.
- Novelty-effect analysis across experiment weeks.
- Interactive Ask-the-Data assistant.

The Ask-the-Data feature is a rule-based, data-backed natural-language interface for supported business questions. It does not require an external LLM or API key.

## 📁 Project Structure

```text
Zippto-Night-Owl-Analytics/
│
├── SQL/
│   ├── 01_Data_Cleaning.sql
│   ├── 02_Business_answers.sql
│   ├── 03_Unit_Economics.sql
│   └── 04_Dashboard_View.sql
│
├── python/
│   └── M4_Experiment_Analysis.py
│
├── powerbi/
│   └── Measures.dax
│
├── dashboard/
│   ├── app.py
│   ├── dashboard_logic.py
│   ├── prepare_data.py
│   ├── dashboard_metrics.csv
│   ├── repeat_counts.csv
│   ├── summary.json
│   ├── requirements.txt
│   └── README.md
│
├── docs/
│   ├── M1_Data_Quality.md
│   ├── CFO_memo.md
│   ├── M7_AI_Judgment.md
│   └── report.pdf
│
├── outputs/
│   ├── answer_table.csv
│   ├── experiment_metrics.csv
│   ├── experiment_weekly.csv
│   └── unit_economics.csv
│
├── bonus/
│   └── Bonus_Analysis.sql
│
├── .gitignore
├── requirements.txt
└── README.md
```

## ⚙️ How to Run the Project

### 1. Clone the Repository

```bash
git clone https://github.com/revathikaja952-bot/Zippto-Night-Owl-Analytics.git
cd Zippto-Night-Owl-Analytics
```

### 2. SQL Server Analysis

- Import the original challenge CSV files into SQL Server.
- Execute the data-cleaning script.
- Create the dashboard view if it does not already exist.
- Execute the unit economics and business questions scripts.

The cleaning script runs in safe audit mode by default. Follow its instructions before creating missing permanent tables.

### 3. Python Experiment Analysis

```bash
python -m pip install -r requirements.txt
python python/M4_Experiment_Analysis.py
```

Enter the local SQL Server name when prompted. A configured SQL Server database and compatible ODBC driver are required.

### 4. Run the Streamlit Dashboard

```bash
python -m pip install -r dashboard/requirements.txt
python -m streamlit run dashboard/app.py
```

The Streamlit dashboard uses prepared aggregate datasets and does not require a local SQL Server connection.

## 🔍 Validation and Limitations

- Business KPIs were cross-checked against SQL outputs and independent dataset calculations.
- Statistical analysis includes confidence intervals and significance testing.
- The revised SQL and SQL-connected Python scripts require execution in the configured local database environment.
- The eight-week experiment does not establish long-term customer lifetime value.
- Conditional night repeat behaviour does not independently establish causality.
- The public dashboard is an interactive historical study snapshot, not a real-time production feed.
- Raw customer records, original order-level data and local database credentials are not published.

## 💡 Final Business Insight

Higher demand does not necessarily translate into higher profitability.

Zippto's free night delivery experiment increased order frequency, but the reduction in contribution margin and high fixed operating costs outweighed the observed demand benefits.

A targeted, financially controlled delivery strategy is recommended over an unconditional free-delivery rollout.

## 👩‍💻 Author

**Revathi Kaja**

Data Analyst | SQL Server | Power BI | Python

[GitHub Profile](https://github.com/revathikaja952-bot)

---


