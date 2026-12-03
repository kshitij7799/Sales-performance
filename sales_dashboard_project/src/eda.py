"""Exploratory data analysis - saves 7 charts to outputs/figures/.

Run directly:  python -m src.eda
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # no display needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src import config

BLUE, ORANGE, GREY, GREEN, RED = "#2F5D8A", "#E07B39", "#8A8F98", "#3E8E5A", "#C0392B"
CAT_COLORS = ["#2F5D8A", "#E07B39", "#3E8E5A", "#8E6BB0"]

plt.rcParams.update({
    "figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.labelsize": 9,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "font.size": 9,
})


def _m(x, _pos=None):
    return f"{x / 1e6:.1f}M"


def _save(fig, name):
    fig.tight_layout()
    path = config.FIG / name
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"[eda] saved {path.relative_to(config.ROOT)}")


def monthly_trend(df):
    full = df[df["year_month"] < df["date"].max().strftime("%Y-%m")]
    m = full.groupby("year_month")[["revenue", "target"]].sum()
    fig, ax = plt.subplots(figsize=(10, 4))
    colors = [ORANGE if int(i[5:]) >= 10 else BLUE for i in m.index]
    ax.bar(m.index, m["revenue"], color=colors, width=0.75, label="Revenue")
    ax.plot(m.index, m["target"], color="black", lw=1.4, marker="o", ms=3, label="Target")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(_m))
    ax.set_xticks(range(0, len(m), 3))
    ax.set_xticklabels(m.index[::3], rotation=45, ha="right")
    ax.set_title("Monthly revenue vs target (Q4 months in orange)")
    ax.set_ylabel("Revenue")
    ax.legend(frameon=False)
    _save(fig, "01_monthly_revenue_vs_target.png")


def region_performance(df):
    g = df.groupby("region").agg(revenue=("revenue", "sum"), target=("target", "sum")).sort_values("revenue")
    g["ach"] = g["revenue"] / g["target"] * 100
    fig, ax = plt.subplots(figsize=(7, 3.8))
    bars = ax.barh(g.index, g["revenue"], color=BLUE)
    for b, a in zip(bars, g["ach"]):
        ax.text(b.get_width() * 1.005, b.get_y() + b.get_height() / 2, f"{a:.1f}% of target",
                va="center", fontsize=8)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(_m))
    ax.set_xlim(0, g["revenue"].max() * 1.22)
    ax.set_title("Total revenue by region")
    _save(fig, "02_revenue_by_region.png")


def category_mix(df):
    g = df.groupby("category").agg(revenue=("revenue", "sum"), net=("net_revenue", "sum")).sort_values("revenue", ascending=False)
    x = np.arange(len(g))
    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.bar(x - 0.2, g["revenue"], 0.4, color=BLUE, label="Gross revenue")
    ax.bar(x + 0.2, g["net"], 0.4, color=ORANGE, label="Net revenue (after discount)")
    ax.set_xticks(x)
    ax.set_xticklabels(g.index)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(_m))
    for i, v in enumerate(g["revenue"]):
        ax.text(i - 0.2, v, f"{v / g['revenue'].sum() * 100:.1f}%", ha="center", va="bottom", fontsize=8)
    ax.set_title("Product category mix (share of gross revenue)")
    ax.legend(frameon=False)
    _save(fig, "03_category_mix.png")


def rep_achievement(df):
    g = df.groupby("rep_alias").agg(revenue=("revenue", "sum"), target=("target", "sum"))
    g["ach"] = g["revenue"] / g["target"] * 100
    g = g.sort_values("ach")
    fig, ax = plt.subplots(figsize=(7, 5))
    cols = [GREEN if a >= 100 else RED for a in g["ach"]]
    ax.barh(g.index, g["ach"], color=cols)
    ax.axvline(100, color="black", lw=1, ls="--")
    ax.set_xlim(g["ach"].min() - 2, g["ach"].max() + 1.5)
    ax.set_xlabel("Target achievement (%)")
    ax.set_title("Sales rep target achievement (anonymised)")
    _save(fig, "04_rep_achievement.png")


def seasonality(df):
    normal = df[~df["anomaly_flag"]]
    g = normal.groupby("quarter")["units_sold"].mean()
    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.bar(g.index, g.values, color=[BLUE, BLUE, BLUE, ORANGE])
    for i, v in enumerate(g.values):
        ax.text(i, v + 0.3, f"{v:.1f}", ha="center", fontsize=9)
    base = g[["Q1", "Q2", "Q3"]].mean()
    ax.axhline(base, color="black", lw=1, ls="--")
    ax.text(3.45, base + 0.3, f"Q1-Q3 avg {base:.1f}", ha="right", fontsize=8)
    ax.set_ylabel("Average units per sales line")
    ax.set_title(f"Seasonality: Q4 volume +{(g['Q4'] / base - 1) * 100:.0f}%")
    _save(fig, "05_seasonality.png")


def discount_effect(df):
    bins = [0, 5, 10, 15, 20, 25.01]
    labels = ["0-5%", "5-10%", "10-15%", "15-20%", "20-25%"]
    d = df[~df["anomaly_flag"]].copy()
    d["band"] = pd.cut(d["discount_pct"], bins=bins, labels=labels, right=False)
    g = d.groupby("band", observed=True).agg(ach=("achievement_pct", "mean"), units=("units_sold", "mean"))
    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.bar(g.index.astype(str), g["ach"], color=BLUE)
    ax.set_ylim(90, 110)
    ax.axhline(100, color="black", lw=1, ls="--")
    ax.set_ylabel("Mean achievement (%)")
    ax.set_xlabel("Discount band")
    ax2 = ax.twinx()
    ax2.plot(g.index.astype(str), g["units"], color=ORANGE, marker="o")
    ax2.set_ylim(0, 40)  # zero-based so a tiny change is not exaggerated
    ax2.set_ylabel("Mean units per line", color=ORANGE)
    ax2.spines["right"].set_visible(True)
    ax.set_title("Discount band vs achievement and volume (no visible effect)")
    _save(fig, "06_discount_effect.png")


def anomaly_view(df):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    n, a = df[~df["anomaly_flag"]], df[df["anomaly_flag"]]
    axes[0].hist(n["units_sold"], bins=40, color=BLUE, alpha=0.85, label="Normal")
    axes[0].hist(a["units_sold"], bins=40, color=RED, alpha=0.9, label="Flagged")
    axes[0].set_xlabel("Units sold per line")
    axes[0].set_ylabel("Lines")
    axes[0].set_title("Units distribution")
    axes[0].legend(frameon=False)
    axes[1].scatter(n["units_sold"], n["achievement_pct"], s=4, color=BLUE, alpha=0.35)
    axes[1].scatter(a["units_sold"], a["achievement_pct"], s=14, color=RED)
    axes[1].axhline(config.TARGET_MISS_THRESHOLD, color="black", lw=1, ls="--")
    axes[1].set_xlabel("Units sold per line")
    axes[1].set_ylabel("Achievement (%)")
    axes[1].set_title(f"Flagged anomalies ({len(a)} lines, {len(a) / len(df) * 100:.1f}%)")
    _save(fig, "07_anomalies.png")


def main() -> None:
    config.ensure_dirs()
    df = pd.read_csv(config.DATA_PROCESSED, parse_dates=["date"])
    for fn in (monthly_trend, region_performance, category_mix, rep_achievement,
               seasonality, discount_effect, anomaly_view):
        fn(df)


if __name__ == "__main__":
    main()
