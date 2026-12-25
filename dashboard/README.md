# Public Streamlit companion dashboard

The original Power BI dashboard remains the project's desktop report. This public companion uses the same cost, cleaning, study and hour-band definitions.

**Deploy on Streamlit Community Cloud:** choose the existing GitHub repository, branch `main`, and main file path `dashboard/app.py`. The requirements in this directory are for the app; the repository's root requirements are for M4 SQL-connected Python.

**Run locally (from repository root):**
```
python -m pip install -r dashboard/requirements.txt
python -m streamlit run dashboard/app.py
```

**Reproducibility:** the public CSVs contain group-level metrics and precomputed distinct/repeat counts for the supported single-selection filters (All or one city/store, band, study week, group). The raw data remains private. To regenerate the dashboard files from the original supplied v1.1 dataset and the existing M4 reference results, run privately:
```
python dashboard/prepare_data.py --raw PATH_TO_ORIGINAL_DATASET --results outputs
```

The file deliberately checks the expected v1.1 population, refund linkage and zero empty enabled store-nights. Do not use it for a different dataset without revisiting these constraints. No raw customer/order identifiers or server credentials are saved. The published view is a fixed study snapshot with live interactive filters, not a real-time connection to SQL Server.

Ask the Data is a deterministic data-backed chat interface covering supported business questions (not an external LLM). Results are calculated from aggregate measures, explicit repeat counts and the validated experiment results. Unsupported questions receive a help response. It needs no API key or payment card. Full-population experiment summaries are deliberately independent of the regular overview slicers.

**Validation:** local Streamlit AppTest reproduced all six overview KPIs; Hyderabad / Night matched 5,061 orders and -₹52.14 per order. The bonus chat example and aggregate data checks passed. Check the final public link in an incognito window after deployment.
