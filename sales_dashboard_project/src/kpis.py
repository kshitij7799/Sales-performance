"""Headline KPIs used by the README, the dashboard checks and the synopsis.

Run directly:  python -m src.kpis
"""
from __future__ import annotations

import json

import pandas as pd

from src import config


def _ach(df: pd.DataFrame, by: str) -> pd.DataFrame:
    g = df.groupby(by).agg(revenue=("revenue", "sum"), target=("target", "sum"),
                           net_revenue=("net_revenue", "sum"), units=("units_sold", "sum"),
                           transactions=("row_id", "count")).reset_index()
    g["achievement_pct"] = (g["revenue"] / g["target"] * 100).round(2)
    return g


def compute_kpis(df: pd.DataFrame) -> dict:
    revenue, target = df["revenue"].sum(), df["target"].sum()
    region, category = _ach(df, "region"), _ach(df, "category")
    rep, product = _ach(df, "rep_alias"), _ach(df, "product_id")
    ym = _ach(df, "year_month")

    normal = df[~df["anomaly_flag"]]
    is_q4 = normal["month"].isin(config.Q4_MONTHS)
    q4_uplift = normal.loc[is_q4, "units_sold"].mean() / normal.loc[~is_q4, "units_sold"].mean() - 1

    # full calendar months only (last month in the data may be partial)
    last = df["date"].max()
    full_months = ym[ym["year_month"] < last.strftime("%Y-%m")] if not last.is_month_end else ym
    best_m = full_months.loc[full_months["revenue"].idxmax()]
    worst_m = full_months.loc[full_months["revenue"].idxmin()]

    by_year = df.groupby("year")["revenue"].sum()
    return {
        "rows": int(len(df)),
        "date_min": df["date"].min().strftime("%Y-%m-%d"),
        "date_max": last.strftime("%Y-%m-%d"),
        "total_revenue": round(float(revenue), 2),
        "total_net_revenue": round(float(df["net_revenue"].sum()), 2),
        "total_target": round(float(target), 2),
        "achievement_pct": round(float(revenue / target * 100), 2),
        "avg_discount_pct": round(float(df["discount_pct"].mean()), 2),
        "total_units": int(df["units_sold"].sum()),
        "target_met_rate_pct": round(float(df["target_met"].mean() * 100), 2),
        "anomaly_rows": int(df["anomaly_flag"].sum()),
        "anomaly_rate_pct": round(float(df["anomaly_flag"].mean() * 100), 2),
        "q4_unit_uplift_pct": round(float(q4_uplift * 100), 2),
        "best_region": region.loc[region["revenue"].idxmax(), "region"],
        "best_region_revenue": round(float(region["revenue"].max()), 2),
        "weakest_region": region.loc[region["revenue"].idxmin(), "region"],
        "weakest_region_revenue": round(float(region["revenue"].min()), 2),
        "best_category": category.loc[category["revenue"].idxmax(), "category"],
        "best_category_share_pct": round(float(category["revenue"].max() / revenue * 100), 2),
        "top_rep_by_revenue": rep.loc[rep["revenue"].idxmax(), "rep_alias"],
        "top_rep_revenue": round(float(rep["revenue"].max()), 2),
        "top_rep_by_achievement": rep.loc[rep["achievement_pct"].idxmax(), "rep_alias"],
        "top_rep_achievement_pct": round(float(rep["achievement_pct"].max()), 2),
        "lowest_rep_by_achievement": rep.loc[rep["achievement_pct"].idxmin(), "rep_alias"],
        "lowest_rep_achievement_pct": round(float(rep["achievement_pct"].min()), 2),
        "top_product": product.loc[product["revenue"].idxmax(), "product_id"],
        "top_product_revenue": round(float(product["revenue"].max()), 2),
        "best_full_month": best_m["year_month"],
        "best_full_month_revenue": round(float(best_m["revenue"]), 2),
        "weakest_full_month": worst_m["year_month"],
        "weakest_full_month_revenue": round(float(worst_m["revenue"]), 2),
        "revenue_by_year": {str(k): round(float(v), 2) for k, v in by_year.items()},
        "revenue_by_region": {r.region: round(float(r.revenue), 2) for r in region.itertuples()},
        "revenue_by_category": {r.category: round(float(r.revenue), 2) for r in category.itertuples()},
        "achievement_by_region": {r.region: float(r.achievement_pct) for r in region.itertuples()},
    }


def main() -> dict:
    config.ensure_dirs()
    df = pd.read_csv(config.DATA_PROCESSED, parse_dates=["date"])
    k = compute_kpis(df)
    config.KPI_JSON.write_text(json.dumps(k, indent=2))
    print(f"[kpis] revenue={k['total_revenue']:,.0f}  target={k['total_target']:,.0f}  "
          f"achievement={k['achievement_pct']}%  Q4 unit uplift={k['q4_unit_uplift_pct']}%")
    return k


if __name__ == "__main__":
    main()
