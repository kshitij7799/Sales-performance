# Sales Performance Dashboard with Excel & Power BI

HCLTech Career Shaper Programme - III Year Industry Project No. 36 (Business Analytics).
A multi-region sales analytics project: revenue vs target, product mix, sales rep performance, seasonality and
anomaly detection, delivered as a Python pipeline, SQL analysis, an Excel workbook, an interactive Streamlit
dashboard and a Power BI model (Power Query + DAX).

## Quick start (VS Code)
1. Install **Python 3.10+** and VS Code with the *Python* extension. Open this folder (`File > Open Folder`).
2. Open a terminal (`Ctrl+` `) and create an environment:
   ```bash
   python -m venv .venv
   # Windows:  .venv\Scripts\activate        macOS/Linux:  source .venv/bin/activate
   pip install -r requirements.txt
   ```
   In VS Code choose the interpreter: `Ctrl+Shift+P > Python: Select Interpreter > .venv`.
3. Run the whole pipeline (about 2 seconds): `python run_all.py`
4. Start the dashboard: `streamlit run app/dashboard.py` (opens http://localhost:8501)
5. Run the tests: `pytest -q` (10 tests)

Shortcut: **Run and Debug** (`F5`) has three ready-made configurations - pipeline, dashboard, tests.

## What you get
| Output | Where |
|---|---|
| Cleaned dataset (5,000 rows) | `data/processed/sales_clean.csv` |
| Data dictionary (all 24 columns described) | `data/data_dictionary.csv` |
| 7 EDA charts | `outputs/figures/` |
| SQL results (9 queries, window functions) | `outputs/tables/`, database `outputs/sales.db` |
| Excel workbook (formulas + native charts) | `outputs/Sales_Performance_Workbook.xlsx` |
| KPI summary / cleaning report | `outputs/kpi_summary.json`, `outputs/cleaning_report.json` |
| Interactive dashboard | `app/dashboard.py` |
| Power BI Power Query, DAX, theme, build guide | `powerbi/` |

## Project structure
```
data/raw/          dataset.csv (500 supplied + 4,500 AI-generated rows), anomaly_log.csv
data/processed/    sales_clean.csv
data/private/      rep_alias_map.csv  (REP01 -> Rep A; do NOT share)
src/               cleaning.py, kpis.py, eda.py, sql_analysis.py, build_excel.py, data_dictionary.py, config.py
app/dashboard.py   Streamlit dashboard
sql/queries.sql    analytical SQL
powerbi/           power_query.m, measures.dax, theme.json, README_powerbi.md
tests/             pytest suite
docs/              diagrams and dashboard screenshots
```

## Method in one paragraph
`cleaning.py` standardises text, validates types and ranges, checks `revenue = units x price`, derives net revenue,
variance, achievement %, time keys, anonymises sales reps and flags anomalies (<=2 units, seasonal volume spikes via a
robust MAD z-score, revenue < 75% of target). Everything downstream reads `sales_clean.csv`, so Excel, SQL, Streamlit and
Power BI show the same numbers.

## Important notes
* **The data is synthetic** (the 4,500 extra rows were generated with an AI tool following the pattern of the supplied 500). Differences between regions or categories are small and should not be read as real business findings. The Q4 uplift (~+30%) is deliberate.
* `revenue` is **gross**; `net_revenue` deducts `discount_pct`.
* In the source data a `product_id` is not tied to one category (all 50 products appear under several categories). The project keeps the category recorded on each line; a real product master table would fix this.
* **Anonymisation:** share only `rep_alias` values. Keep `data/private/` out of anything you submit or publish.
* Power BI Desktop is Windows-only; the `.pbix` file is not included. Follow `powerbi/README_powerbi.md` to assemble it from the supplied Power Query / DAX in ~30 minutes.
* Currency is not specified in the source data, so no currency symbol is shown.
