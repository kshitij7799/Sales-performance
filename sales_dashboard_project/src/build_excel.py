"""Build the Excel workbook: data sheet + formula-driven summary sheets with native charts.

All summary numbers are live Excel formulas (SUMIFS etc.) pointing at the 'Data' sheet, so the
workbook recalculates if rows are edited. Excel PivotTables can be added on top of the Data
table (see README: Insert > PivotTable > Data).

Run directly:  python -m src.build_excel
"""
from __future__ import annotations

import pandas as pd
import xlsxwriter
from xlsxwriter.utility import xl_col_to_name

from src import config

DATA_COLS = ["date", "year", "quarter", "year_month", "region", "rep_alias", "product_id",
             "category", "units_sold", "unit_price", "revenue", "discount_pct", "net_revenue",
             "target", "variance", "achievement_pct", "target_met", "anomaly_flag", "anomaly_type"]


def build(df: pd.DataFrame, path=None) -> str:
    path = path or config.EXCEL
    d = df[DATA_COLS].copy()
    d["date"] = pd.to_datetime(d["date"])
    n = len(d)
    wb = xlsxwriter.Workbook(str(path))

    navy = "#1F3A5F"
    f_title = wb.add_format({"bold": True, "font_size": 16, "font_color": navy})
    f_head = wb.add_format({"bold": True, "bg_color": navy, "font_color": "white", "border": 1, "align": "center"})
    f_money = wb.add_format({"num_format": "#,##0", "border": 1})
    f_pct = wb.add_format({"num_format": "0.0%", "border": 1})
    f_int = wb.add_format({"num_format": "#,##0", "border": 1})
    f_txt = wb.add_format({"border": 1})
    f_note = wb.add_format({"italic": True, "font_color": "#555555", "text_wrap": True, "valign": "top"})
    f_date = wb.add_format({"num_format": "yyyy-mm-dd"})
    f_kpi_lbl = wb.add_format({"bold": True, "bg_color": "#E8EEF5", "border": 1})
    f_bold_money = wb.add_format({"bold": True, "num_format": "#,##0", "border": 1})
    f_bold_pct = wb.add_format({"bold": True, "num_format": "0.0%", "border": 1})

    # ---------------- Data sheet ----------------
    ws_data = wb.add_worksheet("Data")
    ws_data.add_table(0, 0, n, len(DATA_COLS) - 1, {
        "name": "SalesData", "style": "Table Style Medium 2",
        "columns": [{"header": c} for c in DATA_COLS]})
    for r, row in enumerate(d.itertuples(index=False), start=1):
        for c, v in enumerate(row):
            if c == 0:
                ws_data.write_datetime(r, c, v.to_pydatetime(), f_date)
            elif isinstance(v, (bool,)) or str(type(v)).endswith("bool_'>"):
                ws_data.write_boolean(r, c, bool(v))
            else:
                ws_data.write(r, c, v)
    ws_data.set_column(0, 0, 11)
    ws_data.set_column(1, len(DATA_COLS) - 1, 14)
    ws_data.freeze_panes(1, 0)

    def rng(col):  # absolute range on Data sheet for a column
        i = DATA_COLS.index(col)
        L = xl_col_to_name(i)
        return f"Data!${L}$2:${L}${n + 1}"

    # ---------------- Summary sheet ----------------
    ws = wb.add_worksheet("Summary")
    ws.set_column(0, 0, 30)
    ws.set_column(1, 8, 16)
    ws.write(0, 0, "Sales Performance Summary", f_title)
    ws.write(1, 0, "All figures are formulas on the Data sheet. Revenue is gross (before discount).", f_note)
    total_rev, total_tgt = d["revenue"].sum(), d["target"].sum()
    kpis = [
        ("Total revenue", f"=SUM({rng('revenue')})", d["revenue"].sum(), f_bold_money),
        ("Net revenue (after discount)", f"=SUM({rng('net_revenue')})", d["net_revenue"].sum(), f_bold_money),
        ("Total target", f"=SUM({rng('target')})", total_tgt, f_bold_money),
        ("Target achievement", "=B4/B6", total_rev / total_tgt, f_bold_pct),
        ("Variance to target", "=B4-B6", total_rev - total_tgt, f_bold_money),
        ("Average discount", f"=AVERAGE({rng('discount_pct')})/100", d["discount_pct"].mean() / 100, f_bold_pct),
        ("Sales lines", f"=COUNTA({rng('region')})", n, f_bold_money),
        ("Anomaly lines", f"=COUNTIF({rng('anomaly_flag')},TRUE)", int(d["anomaly_flag"].sum()), f_bold_money),
    ]
    for i, (label, formula, val, fmt) in enumerate(kpis):
        ws.write(3 + i, 0, label, f_kpi_lbl)
        ws.write_formula(3 + i, 1, formula, fmt, val)

    def block(top, title, key, items, chart_title, chart_type, chart_cell):
        ws.write(top, 0, title, wb.add_format({"bold": True, "font_size": 12, "font_color": navy}))
        for j, h in enumerate([key.title().replace("_", " "), "Revenue", "Target", "Achievement", "Share"]):
            ws.write(top + 1, j, h, f_head)
        first = top + 2
        for k, it in enumerate(items):
            r = first + k
            sub = d[d[key] == it]
            ws.write(r, 0, it, f_txt)
            ws.write_formula(r, 1, f"=SUMIFS({rng('revenue')},{rng(key)},$A{r + 1})", f_money, sub["revenue"].sum())
            ws.write_formula(r, 2, f"=SUMIFS({rng('target')},{rng(key)},$A{r + 1})", f_money, sub["target"].sum())
            ws.write_formula(r, 3, f"=B{r + 1}/C{r + 1}", f_pct, sub["revenue"].sum() / sub["target"].sum())
            ws.write_formula(r, 4, f"=B{r + 1}/$B$4", f_pct, sub["revenue"].sum() / total_rev)
        last = first + len(items) - 1
        ch = wb.add_chart({"type": chart_type})
        ch.add_series({"name": "Revenue", "categories": ["Summary", first, 0, last, 0],
                       "values": ["Summary", first, 1, last, 1], "fill": {"color": navy},
                       "data_labels": {"value": chart_type == "pie", "percentage": chart_type == "pie"}})
        if chart_type == "column":
            ch.add_series({"name": "Target", "categories": ["Summary", first, 0, last, 0],
                           "values": ["Summary", first, 2, last, 2], "fill": {"color": "#E07B39"}})
        ch.set_title({"name": chart_title})
        ch.set_size({"width": 480, "height": 280})
        ws.insert_chart(chart_cell, ch)
        return last + 2

    nxt = block(13, "By region", "region", sorted(d["region"].unique()),
                "Revenue vs target by region", "column", "G4")
    nxt = block(nxt, "By category", "category", sorted(d["category"].unique()),
                "Revenue share by category", "pie", "G20")
    block(nxt, "By quarter", "quarter", sorted(d["quarter"].unique()),
          "Revenue by quarter", "column", "G36")

    # ---------------- Monthly sheet ----------------
    wm = wb.add_worksheet("Monthly")
    wm.set_column(0, 0, 12)
    wm.set_column(1, 5, 16)
    wm.write(0, 0, "Monthly revenue vs target", f_title)
    for j, h in enumerate(["Year-month", "Revenue", "Target", "Achievement", "MoM growth"]):
        wm.write(2, j, h, f_head)
    months = sorted(d["year_month"].unique())
    prev = None
    for k, ym in enumerate(months):
        r = 3 + k
        sub = d[d["year_month"] == ym]
        rev, tgt = sub["revenue"].sum(), sub["target"].sum()
        wm.write(r, 0, ym, f_txt)
        wm.write_formula(r, 1, f"=SUMIFS({rng('revenue')},{rng('year_month')},$A{r + 1})", f_money, rev)
        wm.write_formula(r, 2, f"=SUMIFS({rng('target')},{rng('year_month')},$A{r + 1})", f_money, tgt)
        wm.write_formula(r, 3, f"=B{r + 1}/C{r + 1}", f_pct, rev / tgt)
        if k == 0:
            wm.write(r, 4, "", f_txt)
        else:
            wm.write_formula(r, 4, f"=B{r + 1}/B{r}-1", f_pct, rev / prev - 1)
        prev = rev
    last = 3 + len(months) - 1
    ch = wb.add_chart({"type": "line"})
    ch.add_series({"name": "Revenue", "categories": ["Monthly", 3, 0, last, 0],
                   "values": ["Monthly", 3, 1, last, 1], "line": {"color": navy, "width": 2.25}})
    ch.add_series({"name": "Target", "categories": ["Monthly", 3, 0, last, 0],
                   "values": ["Monthly", 3, 2, last, 2], "line": {"color": "#E07B39", "dash_type": "dash"}})
    ch.set_title({"name": "Monthly revenue vs target (last month may be partial)"})
    ch.set_size({"width": 760, "height": 340})
    ch.set_x_axis({"num_font": {"rotation": -45}, "interval_unit": 3})
    wm.insert_chart("G3", ch)

    # ---------------- Rep leaderboard ----------------
    wr = wb.add_worksheet("Reps")
    wr.set_column(0, 0, 14)
    wr.set_column(1, 4, 16)
    wr.write(0, 0, "Sales rep leaderboard (anonymised)", f_title)
    for j, h in enumerate(["Rep", "Revenue", "Target", "Achievement", "Rank"]):
        wr.write(2, j, h, f_head)
    g = d.groupby("rep_alias").agg(revenue=("revenue", "sum"), target=("target", "sum"))
    g["ach"] = g["revenue"] / g["target"]
    g = g.sort_values("ach", ascending=False)
    ranks = g["ach"].rank(ascending=False, method="min").astype(int)
    for k, (rep, row) in enumerate(g.iterrows()):
        r = 3 + k
        wr.write(r, 0, rep, f_txt)
        wr.write_formula(r, 1, f"=SUMIFS({rng('revenue')},{rng('rep_alias')},$A{r + 1})", f_money, row["revenue"])
        wr.write_formula(r, 2, f"=SUMIFS({rng('target')},{rng('rep_alias')},$A{r + 1})", f_money, row["target"])
        wr.write_formula(r, 3, f"=B{r + 1}/C{r + 1}", f_pct, row["ach"])
        wr.write_formula(r, 4, f"=RANK(D{r + 1},$D$4:$D${3 + len(g)})", f_int, int(ranks[rep]))
    wr.conditional_format(3, 3, 2 + len(g), 3, {"type": "3_color_scale", "min_color": "#F4B6B0",
                                                  "mid_color": "#FFFFFF", "max_color": "#B7E1C1"})
    ch = wb.add_chart({"type": "bar"})
    ch.add_series({"name": "Achievement", "categories": ["Reps", 3, 0, 2 + len(g), 0],
                   "values": ["Reps", 3, 3, 2 + len(g), 3], "fill": {"color": navy}})
    ch.set_title({"name": "Target achievement by rep"})
    ch.set_y_axis({"reverse": True})
    ch.set_x_axis({"min": 0.9, "num_format": "0%"})
    ch.set_legend({"none": True})
    ch.set_size({"width": 520, "height": 480})
    wr.insert_chart("G3", ch)

    # ---------------- Anomalies ----------------
    wa = wb.add_worksheet("Anomalies")
    wa.write(0, 0, "Flagged anomalies (rule based)", f_title)
    a = d[d["anomaly_flag"]][["date", "region", "rep_alias", "product_id", "category", "units_sold",
                              "revenue", "target", "achievement_pct", "anomaly_type"]]
    for j, h in enumerate(a.columns):
        wa.write(2, j, h, f_head)
    for r, row in enumerate(a.itertuples(index=False), start=3):
        for c, v in enumerate(row):
            if c == 0:
                wa.write_datetime(r, c, v.to_pydatetime(), f_date)
            else:
                wa.write(r, c, v)
    wa.set_column(0, 9, 15)
    wa.autofilter(2, 0, 2 + len(a), len(a.columns) - 1)

    # ---------------- README ----------------
    wi = wb.add_worksheet("README")
    wi.set_column(0, 0, 110)
    lines = [
        "Sales Performance Workbook",
        "Sheets: Summary (KPIs, region/category/quarter), Monthly (trend + MoM), Reps (leaderboard), Anomalies, Data.",
        "Data is the cleaned dataset (data/processed/sales_clean.csv). Rep names are anonymised aliases.",
        "To drill down: click inside the Data table > Insert > PivotTable. Suggested layout: Rows = region > category,",
        "Columns = year, Values = Sum of revenue and Sum of target. Add slicers for region, category and quarter.",
        "Revenue is gross (units x price). Net revenue deducts discount_pct.",
    ]
    for i, t in enumerate(lines):
        wi.write(i, 0, t, f_title if i == 0 else f_note)
    wb.worksheets_objs.insert(0, wb.worksheets_objs.pop())  # README first
    wb.close()
    return str(path)


def main() -> str:
    config.ensure_dirs()
    df = pd.read_csv(config.DATA_PROCESSED, parse_dates=["date"])
    p = build(df)
    print(f"[excel] saved {config.EXCEL.relative_to(config.ROOT)}")
    return p


if __name__ == "__main__":
    main()
