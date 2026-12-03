# Building the Power BI report (about 30-40 minutes)

Power BI Desktop runs on Windows only and `.pbix` files cannot be generated outside it, so this folder
gives you everything needed to assemble the report quickly: Power Query code, all DAX, a theme and a
page-by-page layout. The numbers should match the Streamlit dashboard and the Excel workbook.

## 1. Load the data
1. Run `python run_all.py` first (creates `data/processed/sales_clean.csv`).
2. Power BI Desktop > **Transform data > Manage parameters > New**: name `ProjectFolder`, type Text, value = full path of this project folder.
3. **New source > Blank query > Advanced editor**, paste `power_query.m`, name the query `sales_clean`. Close & Apply.

## 2. Model
1. **New table**: paste the `Date` table from `measures.dax`; Mark as date table (`Date[Date]`).
2. Relationship: `Date[Date]` (one) -> `sales_clean[date]` (many), single direction.
3. Sort `Date[Month]` by `Date[Month No]`.
4. Add every measure from `measures.dax` to `sales_clean` (Modeling > New measure).
5. View > Themes > Browse for themes > `theme.json`.

## 3. Report pages
| Page | Visuals |
|---|---|
| **Executive overview** | Cards: Total Revenue, Net Revenue, Target Achievement %, Target Met Rate %, YoY Growth %. Combo chart: revenue (columns) + target (line) by `Date[Year-Month]`. Slicers: Year, Region, Category. Dynamic title = `[Title Revenue]`. |
| **Region & product drill-down** | Matrix with Region > Category > product_id (drill down on) showing Revenue, Target, Achievement %. Treemap by category. Filled map or bar by region. Top-N filter (10) on product_id. |
| **Sales rep performance** | Bar chart: `rep_alias` by Target Achievement % with a 100% constant line. Table with `Rep Rank by Achievement`. Scatter: revenue vs achievement. |
| **Seasonality & trends** | Line: Revenue vs Revenue LY. Column: Revenue by Quarter (colour by `Date[Is Q4]`). Area: Revenue YTD by month for each year. |
| **Anomalies** | Cards: Anomaly Lines, Anomaly Rate %. Bar: lines by `anomaly_type`. Detail table filtered to `anomaly_flag = TRUE`. |

Add **Drill-through** from Region/Category to a detail page and a **bookmark** pair ("All data" / "Excluding anomalies") using `[Revenue Excl Anomalies]`.

## 4. Check your numbers (full dataset, no filters)
Total Revenue 1,242,116,964 | Total Target 1,259,008,809 | Achievement 98.66% | Anomaly lines 138.
If a card differs, check the `ProjectFolder` path and column types.

## 5. Sharing
Rep names are already anonymised aliases (Rep A..Rep T). Do not import `data/private/rep_alias_map.csv`.
