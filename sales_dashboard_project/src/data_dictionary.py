"""Generate data/data_dictionary.csv (all raw + derived columns described).

Run directly:  python -m src.data_dictionary
"""
from __future__ import annotations

import pandas as pd

from src import config

# column -> (data_type, source, description)
DESCRIPTIONS = {
    "row_id": ("integer", "derived", "Row number in the raw file (1-based). Used to trace a clean row back to the source and to the anomaly log."),
    "date": ("date (YYYY-MM-DD)", "raw", "Calendar date on which the sales line was recorded."),
    "year": ("integer", "derived", "Calendar year extracted from date."),
    "quarter": ("text (Q1-Q4)", "derived", "Calendar quarter. Q4 (Oct-Dec) carries a ~30% seasonal volume uplift."),
    "month": ("integer (1-12)", "derived", "Calendar month number extracted from date."),
    "month_name": ("text", "derived", "Three-letter month name (Jan..Dec) for chart labels."),
    "year_month": ("text (YYYY-MM)", "derived", "Year-month key used for monthly trends and sorting."),
    "region": ("text", "raw", "Sales region: North, South, East, West or Central."),
    "sales_rep": ("text", "raw", "Raw sales representative code (REP01-REP20). Removed from the clean data for anonymisation."),
    "rep_alias": ("text", "derived", "Anonymised representative label (Rep A .. Rep T). Use this in shared reports."),
    "product_id": ("text", "raw", "Product code P001-P050. Note: the source data does not map a product to a single category."),
    "category": ("text", "raw", "Product category recorded on the sales line: Electronics, Apparel, Furniture or FMCG."),
    "units_sold": ("integer", "raw", "Number of units sold on the line (must be > 0)."),
    "unit_price": ("decimal", "raw", "List price per unit in currency units, before discount."),
    "revenue": ("decimal", "raw", "Gross revenue = units_sold x unit_price (before discount). Verified during cleaning."),
    "discount_pct": ("decimal (0-100)", "raw", "Discount given on the line, as a percentage of gross revenue."),
    "discount_amount": ("decimal", "derived", "revenue x discount_pct / 100."),
    "net_revenue": ("decimal", "derived", "revenue - discount_amount (revenue after discount)."),
    "target": ("decimal", "raw", "Sales target for the line in currency units."),
    "variance": ("decimal", "derived", "revenue - target. Positive = ahead of target."),
    "achievement_pct": ("decimal", "derived", "revenue / target x 100."),
    "target_met": ("boolean", "derived", "True when revenue >= target."),
    "anomaly_flag": ("boolean", "derived", "True when a rule flags the row: near-zero units, volume spike or target miss."),
    "anomaly_type": ("text", "derived", "none, near_zero_units, volume_spike, target_miss (or combined with '+')."),
}


def build(raw: pd.DataFrame, clean: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col, (dtype, source, desc) in DESCRIPTIONS.items():
        frame = raw if source == "raw" else clean
        if col not in frame.columns:
            frame = raw if col in raw.columns else clean
        s = frame[col]
        samples = [str(v) for v in s.head(3).tolist()]
        samples += [""] * (3 - len(samples))
        rows.append({
            "column_name": col, "source": source, "data_type": dtype,
            "sample_value_1": samples[0], "sample_value_2": samples[1], "sample_value_3": samples[2],
            "nullable": "Yes" if s.isna().any() else "No", "description": desc,
        })
    return pd.DataFrame(rows)


def main() -> pd.DataFrame:
    from src import cleaning
    config.ensure_dirs()
    raw = cleaning.load_raw()
    clean = pd.read_csv(config.DATA_PROCESSED)
    out = build(raw, clean)
    out.to_csv(config.DICTIONARY, index=False)
    print(f"[dictionary] wrote {len(out)} columns -> {config.DICTIONARY.relative_to(config.ROOT)}")
    return out


if __name__ == "__main__":
    main()
