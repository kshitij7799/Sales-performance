"""Run with:  pytest -q"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import cleaning, config, kpis  # noqa: E402


@pytest.fixture(scope="module")
def result():
    raw = cleaning.load_raw()
    df, report, alias = cleaning.clean(raw)
    return raw, df, report, alias


def test_row_count_and_columns(result):
    raw, df, report, _ = result
    assert len(raw) == 5000
    assert len(df) == report["rows_clean"] == 5000
    assert not df.isna().any().any()


def test_revenue_equals_units_times_price(result):
    _, df, _, _ = result
    assert ((df["units_sold"] * df["unit_price"]).round(2) - df["revenue"]).abs().max() < 0.011


def test_derived_columns(result):
    _, df, _, _ = result
    assert ((df["revenue"] - df["discount_amount"]) - df["net_revenue"]).abs().max() < 0.011
    assert ((df["revenue"] / df["target"] * 100) - df["achievement_pct"]).abs().max() < 0.011
    assert (df["target_met"] == (df["revenue"] >= df["target"])).all()


def test_reps_are_anonymised(result):
    _, df, _, alias = result
    assert "sales_rep" not in df.columns
    assert not df["rep_alias"].str.startswith("REP").any()
    assert len(alias) == df["rep_alias"].nunique() == 20


def test_dates_valid_and_five_rows_per_day(result):
    _, df, _, _ = result
    assert df["date"].is_monotonic_increasing
    assert (df.groupby("date").size() == 5).all()


def test_q4_seasonality_present(result):
    _, df, _, _ = result
    k = kpis.compute_kpis(df)
    assert 25 <= k["q4_unit_uplift_pct"] <= 38


def test_anomaly_detection_quality(result):
    _, _, report, _ = result
    ev = report["detection_vs_generation_log"]
    assert ev["precision"] >= 0.95
    assert ev["recall"] >= 0.90


def test_kpi_totals_match(result):
    _, df, _, _ = result
    k = kpis.compute_kpis(df)
    assert k["total_revenue"] == pytest.approx(df["revenue"].sum(), abs=0.01)
    assert sum(k["revenue_by_region"].values()) == pytest.approx(k["total_revenue"], abs=0.1)


def test_dirty_data_is_handled():
    raw = cleaning.load_raw().head(20).copy()
    dirty = pd.concat([raw, raw.iloc[[0]]], ignore_index=True)              # duplicate
    dirty.loc[1, "region"] = "  north "                                       # whitespace / case
    dirty.loc[2, "units_sold"] = None                                         # missing
    dirty.loc[3, "category"] = "electronics"                                  # case
    dirty.loc[4, "discount_pct"] = 140                                        # out of range
    df, report, _ = cleaning.clean(dirty)
    assert report["duplicates_removed"] == 1
    assert report["rows_dropped_missing_or_invalid"] == 1
    assert report["rows_dropped_out_of_range"] == 1
    assert "North" in set(df["region"]) and "Electronics" in set(df["category"])


def test_output_files_exist_after_pipeline():
    pytest.importorskip("xlsxwriter")
    cleaning.main()
    assert config.DATA_PROCESSED.exists() and config.CLEAN_REPORT.exists()
