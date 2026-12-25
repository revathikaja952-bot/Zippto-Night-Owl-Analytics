# Zippto Night Owl Analytics

India AI Open Round 2 — Data Analyst (Gen AI). Study: 3 Aug–22 Nov 2026 (16 weeks). Night delivery launched 28 Sep 2026 (eight weeks). Night = 00:00–03:59 IST.

## Findings
Free delivery raised night orders per assigned user by 14.85%, but night contribution per order was −₹21.52 (day ₹97.17) after fixed charges. All four cities were contribution-negative. Base variable contribution per assigned user fell ₹12.48. Recommend a targeted or paid pilot with contribution guardrails.

## Tools
- SQL Server / SQL Server Management Studio: local tables, data cleaning, margin calculation, 12 business answers and dashboard view.
- Python: pandas, numpy, scipy, statsmodels, pyodbc for experiment analysis and inference.
- Power BI Desktop / Power BI Service: original dashboard and publishing. DAX calculated measures and Study Week column.
- Provided Zippto Night Owl v1.1 dataset: orders, customers, stores, riders, experiment_assignment, cost_rider_by_hour, cost_sheet.json, questions and original README. The raw input files and imported PBIX are private local files, not published in this repo.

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

## Submission files
| Requirement | File |
|---|---|
| M1 cleaning | SQL/01_Data_Cleaning.sql, docs/M1_Data_Quality.md |
| M2 unit economics | SQL/03_Unit_Economics.sql, outputs/unit_economics.csv |
| M3 all 12 answers & queries | SQL/02_Business_answers.sql, outputs/answer_table.csv |
| M4 experiment | python/M4_Experiment_Analysis.py, outputs/experiment_metrics.csv, outputs/experiment_weekly.csv |
| M5 dashboard | SQL/04_Dashboard_View.sql (original user view), powerbi/Measures.dax (reference six visible KPI formulas and Study Week) |
| M6 CFO decision | docs/report.pdf page 6, docs/CFO_memo.md |
| M7 AI judgment | docs/M7_AI_Judgment.md, docs/report.pdf page 5 |
| Optional bonus | bonus/Bonus_Analysis.sql, docs/report.pdf page 5 |

**Report:** [report.pdf](docs/report.pdf). Live dashboard URL: add the genuine permitted public Power BI URL after publication.

## Run
Existing database: retain the current cleaned tables and Power BI view. Run 01 in safe audit mode (temporary tables only), then 03 and 02. 04 contains the original CREATE VIEW export: do not rerun on a database where the view is already present. On a fresh database, import the six raw CSV tables into the existing dbo schema; set the explicit create-missing-tables option in 01 only when existing derived tables are absent, then run 04, 03 and 02. Original database uses SQL Server's default case-insensitive identifiers and status comparisons. No separate reconciliation SQL is required; M1, M2 and M3 return the necessary validation outputs.

Python: install only the Python dependencies with `python -m pip install -r requirements.txt`. SQL Server/SSMS/Power BI Desktop and the SQL Server ODBC driver are separate tools, not pip packages. Run `python python/M4_Experiment_Analysis.py` from the repo root. Use the server name from SSMS; optional environment variables ZIPTO_SQL_SERVER, ZIPTO_SQL_DATABASE, ZIPTO_ODBC_DRIVER override the defaults. Never commit machine details or credentials. The original user script was refined to make cohort boundaries, margin definitions, customer-level inference and validation explicit. The supplementary analyses were independently checked against CSVs, not rerun on the owner's SQL Server here.

Power BI: use the existing PBIX and view; no new dashboard or new DAX measures required. The six visible KPI reference formulas are documented; the exact seventh locally created measure has not been provided. All slicers clear: 316,981; ₹179.63M; ₹566.69; ₹86.32 base full margin/order; 85.72% night repeat; 67.82% on-time. 
## 📊 Live Dashboard & Project Report

- [Live Interactive Dashboard — Streamlit](https://zippto-night-owl-analytics-gsvz9nauqmju6u2thbb5pb.streamlit.app/)
- [Complete Analysis Report & CFO Memo](docs/report.pdf)
- [12 Business Questions and Answers](outputs/answer_table.csv)

The interactive dashboard includes city, store, hour band,
study week and experiment group filters, KPI analysis,
city-to-store drill-down, experiment results and a
rule-based Ask-the-Data assistant.


## Validation and limitations
The actual dataset was independently audited (four automated regression checks passed). Outputs are aggregated reference results, cross-checked against user-supplied SQL for store costs and Q6/Q7/Q9. The final modified scripts have not been executed against the user's SQL Server in this environment; validate locally. M2 charges all 896 enabled store-nights including any empty ones; actual data has none. Night repeat is conditional on night buyers. Causal experiment comparisons use all assigned users. 
