"""Load, validate, clean and enrich the raw sales data.

Run directly:  python -m src.cleaning
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src import config

REQUIRED = ["date", "region", "sales_rep", "product_id", "category",
            "units_sold", "unit_price", "revenue", "target", "discount_pct"]
NUMERIC = ["units_sold", "unit_price", "revenue", "target", "discount_pct"]
CATEGORY_MAP = {"electronics": "Electronics", "apparel": "Apparel",
                "furniture": "Furniture", "fmcg": "FMCG"}


# --------------------------------------------------------------------------- #
# loading
# --------------------------------------------------------------------------- #
def load_raw(path=None) -> pd.DataFrame:
    df = pd.read_csv(path or config.DATA_RAW)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"dataset is missing required columns: {missing}")
    return df[REQUIRED].copy()


def make_rep_alias(reps) -> dict:
    """REP01 -> 'Rep A' etc. (anonymisation required by the project brief)."""
    ordered = sorted(set(reps))
    return {r: (f"Rep {chr(65 + i)}" if i < 26 else f"Rep {i + 1}") for i, r in enumerate(ordered)}


# --------------------------------------------------------------------------- #
# anomaly detection (transparent, rule based)
# --------------------------------------------------------------------------- #
def flag_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    """Add anomaly_type / anomaly_flag.

    * near_zero_units : a sales line with <= 2 units
    * volume_spike    : units above median + 3 robust-sigma (MAD) *within its season*
                        (Q4 and non-Q4 are scored separately because Q4 volume is ~30% higher)
    * target_miss     : revenue below 75% of target
    """
    df = df.copy()
    is_q4 = df["month"].isin(config.Q4_MONTHS)
    spike = pd.Series(False, index=df.index)
    for flag in (False, True):
        grp = df.loc[is_q4 == flag, "units_sold"]
        med = grp.median()
        sigma = (grp - med).abs().median() * 1.4826
        spike.loc[grp.index] = grp > med + config.SPIKE_SIGMA * sigma
    checks = pd.DataFrame({
        "near_zero_units": df["units_sold"] <= config.NEAR_ZERO_UNITS,
        "volume_spike": spike,
        "target_miss": df["achievement_pct"] < config.TARGET_MISS_THRESHOLD,
    })
    df["anomaly_type"] = checks.apply(
        lambda r: "+".join(k for k, v in r.items() if v) or "none", axis=1)
    df["anomaly_flag"] = df["anomaly_type"] != "none"
    return df


def evaluate_detection(df: pd.DataFrame, log_path=None) -> dict:
    """Compare detected anomalies with the generation log (labelled rows only)."""
    log_path = log_path or config.ANOMALY_LOG
    if not log_path.exists():
        return {}
    log = pd.read_csv(log_path)
    lab = df[df["row_id"] > config.ORIGINAL_ROWS].copy()
    truth = lab["row_id"].isin(log["csv_data_row"])
    pred = lab["anomaly_flag"]
    tp, fp, fn = int((truth & pred).sum()), int((~truth & pred).sum()), int((truth & ~pred).sum())
    out = {
        "labelled_rows": int(len(lab)), "true_anomalies": int(truth.sum()),
        "detected": int(pred.sum()), "true_positives": tp, "false_positives": fp,
        "false_negatives": fn,
        "precision": round(tp / (tp + fp), 4) if tp + fp else None,
        "recall": round(tp / (tp + fn), 4) if tp + fn else None,
    }
    by_type = {}
    merged = lab.merge(log[["csv_data_row", "anomaly_type"]].rename(
        columns={"csv_data_row": "row_id", "anomaly_type": "true_type"}), on="row_id")
    for t, g in merged.groupby("true_type"):
        by_type[t] = round(float(g["anomaly_flag"].mean()), 4)
    out["recall_by_type"] = by_type
    return out


# --------------------------------------------------------------------------- #
# cleaning
# --------------------------------------------------------------------------- #
def clean(raw: pd.DataFrame):
    """Return (clean_df, report_dict, alias_map)."""
    rep: dict = {"rows_raw": int(len(raw))}
    df = raw.copy()
    if "row_id" not in df.columns:
        df.insert(0, "row_id", np.arange(1, len(df) + 1))

    # 1. standardise text
    for c in ["region", "sales_rep", "product_id", "category"]:
        df[c] = df[c].astype("string").str.strip()
    df["region"] = df["region"].str.title()
    df["sales_rep"] = df["sales_rep"].str.upper()
    df["product_id"] = df["product_id"].str.upper()
    df["category"] = df["category"].str.lower().map(CATEGORY_MAP)

    # 2. types
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    for c in NUMERIC:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    # 3. missing / invalid / duplicate rows
    n = len(df)
    df = df.dropna().copy()
    rep["rows_dropped_missing_or_invalid"] = int(n - len(df))
    n = len(df)
    df = df.drop_duplicates(subset=REQUIRED)
    rep["duplicates_removed"] = int(n - len(df))
    ok = ((df["units_sold"] > 0) & (df["unit_price"] > 0) & (df["target"] > 0)
          & df["discount_pct"].between(0, 100))
    rep["rows_dropped_out_of_range"] = int((~ok).sum())
    df = df[ok].copy()
    df["units_sold"] = df["units_sold"].astype(int)

    # 4. integrity: revenue must equal units x price
    recomputed = (df["units_sold"] * df["unit_price"]).round(2)
    rep["revenue_mismatch_rows_fixed"] = int(((recomputed - df["revenue"]).abs() > 0.01).sum())
    df["revenue"] = recomputed

    # 5. data-model observation: product -> category is not 1:1 in the source data
    cats_per_product = df.groupby("product_id")["category"].nunique()
    rep["products_total"] = int(cats_per_product.size)
    rep["products_with_multiple_categories"] = int((cats_per_product > 1).sum())

    # 6. derived columns
    df = df.sort_values("date", kind="stable").reset_index(drop=True)
    df["year"] = df["date"].dt.year
    df["quarter"] = "Q" + df["date"].dt.quarter.astype(str)
    df["month"] = df["date"].dt.month
    df["month_name"] = df["date"].dt.strftime("%b")
    df["year_month"] = df["date"].dt.strftime("%Y-%m")
    df["discount_amount"] = (df["revenue"] * df["discount_pct"] / 100).round(2)
    df["net_revenue"] = (df["revenue"] - df["discount_amount"]).round(2)
    df["variance"] = (df["revenue"] - df["target"]).round(2)
    df["achievement_pct"] = (df["revenue"] / df["target"] * 100).round(2)
    df["target_met"] = df["revenue"] >= df["target"]

    # 7. anonymise reps (brief: "Anonymise rep names in shared reports")
    alias = make_rep_alias(df["sales_rep"])
    df["rep_alias"] = df["sales_rep"].map(alias)
    df = df.drop(columns=["sales_rep"])

    # 8. anomalies
    df = flag_anomalies(df)
    rep["rows_clean"] = int(len(df))
    rep["anomalies_flagged"] = int(df["anomaly_flag"].sum())
    rep["anomaly_rate_pct"] = round(float(df["anomaly_flag"].mean() * 100), 2)
    rep["date_min"] = df["date"].min().strftime("%Y-%m-%d")
    rep["date_max"] = df["date"].max().strftime("%Y-%m-%d")
    rep["detection_vs_generation_log"] = evaluate_detection(df)

    cols = ["row_id", "date", "year", "quarter", "month", "month_name", "year_month",
            "region", "rep_alias", "product_id", "category", "units_sold", "unit_price",
            "revenue", "discount_pct", "discount_amount", "net_revenue", "target",
            "variance", "achievement_pct", "target_met", "anomaly_flag", "anomaly_type"]
    return df[cols], rep, alias


def main() -> pd.DataFrame:
    config.ensure_dirs()
    raw = load_raw()
    df, report, alias = clean(raw)
    df.to_csv(config.DATA_PROCESSED, index=False)
    pd.DataFrame({"sales_rep": list(alias), "rep_alias": list(alias.values())}).to_csv(
        config.REP_ALIAS_MAP, index=False)
    config.CLEAN_REPORT.write_text(json.dumps(report, indent=2))
    print(f"[cleaning] {report['rows_raw']} raw rows -> {report['rows_clean']} clean rows "
          f"({report['anomalies_flagged']} anomalies flagged)")
    print(f"[cleaning] saved {config.DATA_PROCESSED.relative_to(config.ROOT)}")
    return df


if __name__ == "__main__":
    main()
