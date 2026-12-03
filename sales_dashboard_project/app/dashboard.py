"""Interactive Sales Performance Dashboard (Streamlit).

Run from the project root:   streamlit run app/dashboard.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import cleaning, config

NAVY, ORANGE, GREEN, RED = "#1F3A5F", "#E07B39", "#3E8E5A", "#C0392B"

st.set_page_config(page_title="Sales Performance Dashboard", page_icon="📊", layout="wide")


def money(x: float) -> str:
    if abs(x) >= 1e9:
        return f"{x / 1e9:.2f}B"
    if abs(x) >= 1e6:
        return f"{x / 1e6:.2f}M"
    if abs(x) >= 1e3:
        return f"{x / 1e3:.1f}K"
    return f"{x:,.0f}"


@st.cache_data(show_spinner=False)
def load_data() -> pd.DataFrame:
    if not config.DATA_PROCESSED.exists():
        cleaning.main()
    return pd.read_csv(config.DATA_PROCESSED, parse_dates=["date"])


df_all = load_data()

# ------------------------------------------------------------------ sidebar
st.sidebar.title("Filters")
dmin, dmax = df_all["date"].min().date(), df_all["date"].max().date()
picked = st.sidebar.date_input("Date range", (dmin, dmax), min_value=dmin, max_value=dmax)
start, end = (picked if isinstance(picked, (tuple, list)) and len(picked) == 2 else (dmin, dmax))
regions = st.sidebar.multiselect("Region", sorted(df_all["region"].unique()), default=sorted(df_all["region"].unique()))
cats = st.sidebar.multiselect("Category", sorted(df_all["category"].unique()), default=sorted(df_all["category"].unique()))
reps = st.sidebar.multiselect("Sales rep (anonymised)", sorted(df_all["rep_alias"].unique()), default=sorted(df_all["rep_alias"].unique()))
excl = st.sidebar.checkbox("Exclude flagged anomalies", value=False)

df = df_all[
    (df_all["date"].dt.date >= start) & (df_all["date"].dt.date <= end)
    & df_all["region"].isin(regions) & df_all["category"].isin(cats) & df_all["rep_alias"].isin(reps)
]
if excl:
    df = df[~df["anomaly_flag"]]

st.title("📊 Sales Performance Dashboard")
st.caption("Multi-region sales analytics: revenue, targets, product mix and rep performance. "
           "Revenue is gross (before discount); sales reps are shown as anonymised aliases.")

if df.empty:
    st.warning("No data for the selected filters.")
    st.stop()

# ------------------------------------------------------------------ KPIs
rev, tgt = df["revenue"].sum(), df["target"].sum()
c = st.columns(6)
c[0].metric("Revenue", money(rev))
c[1].metric("Net revenue", money(df["net_revenue"].sum()))
c[2].metric("Target achievement", f"{rev / tgt * 100:.1f}%", f"{(rev - tgt) / 1e6:+.1f}M vs target")
c[3].metric("Lines meeting target", f"{df['target_met'].mean() * 100:.1f}%")
c[4].metric("Avg discount", f"{df['discount_pct'].mean():.1f}%")
c[5].metric("Anomalies", f"{int(df['anomaly_flag'].sum()):,}", f"{df['anomaly_flag'].mean() * 100:.1f}% of lines", delta_color="off")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Overview", "Regions & products", "Sales reps", "Anomalies", "Data"])

# ------------------------------------------------------------------ overview
with tab1:
    grain = st.radio("Trend grain", ["Month", "Quarter"], horizontal=True)
    key = "year_month" if grain == "Month" else None
    d = df.copy()
    if key is None:
        d["period"] = d["year"].astype(str) + "-" + d["quarter"]
    else:
        d["period"] = d["year_month"]
    t = d.groupby("period", as_index=False).agg(revenue=("revenue", "sum"), target=("target", "sum"))
    t["achievement_pct"] = t["revenue"] / t["target"] * 100
    fig = go.Figure()
    fig.add_bar(x=t["period"], y=t["revenue"], name="Revenue", marker_color=NAVY)
    fig.add_scatter(x=t["period"], y=t["target"], name="Target", mode="lines+markers", line=dict(color=ORANGE, width=2))
    fig.update_layout(title=f"Revenue vs target by {grain.lower()}", height=380, margin=dict(t=50, b=10),
                      legend=dict(orientation="h", y=1.1), xaxis_title=None, yaxis_title="Revenue")
    st.plotly_chart(fig, width="stretch")
    st.caption("The latest month in the data may be partial. Q4 months (Oct-Dec) show the seasonal uplift.")

    a, b = st.columns(2)
    q = df[~df["anomaly_flag"]].groupby("quarter", as_index=False)["units_sold"].mean()
    f2 = px.bar(q, x="quarter", y="units_sold", title="Average units per sales line by quarter (seasonality)",
                color="quarter", color_discrete_sequence=[NAVY, NAVY, NAVY, ORANGE])
    f2.update_layout(showlegend=False, height=320, margin=dict(t=50, b=10), yaxis_title="Avg units")
    a.plotly_chart(f2, width="stretch")
    cat = df.groupby("category", as_index=False)["revenue"].sum()
    f3 = px.pie(cat, names="category", values="revenue", hole=0.5, title="Revenue share by category",
                color_discrete_sequence=[NAVY, ORANGE, GREEN, "#8E6BB0"])
    f3.update_layout(height=320, margin=dict(t=50, b=10))
    b.plotly_chart(f3, width="stretch")

# ------------------------------------------------------------------ drill-down
with tab2:
    st.subheader("Drill-down: region → category → product")
    sun = df.groupby(["region", "category", "product_id"], as_index=False)["revenue"].sum()
    fig = px.sunburst(sun, path=["region", "category", "product_id"], values="revenue",
                      color_discrete_sequence=px.colors.qualitative.Safe)
    fig.update_layout(height=560, margin=dict(t=10, b=10))
    st.plotly_chart(fig, width="stretch")
    st.caption("Click a region to zoom into its categories, then a category to see its products.")

    l, r = st.columns(2)
    reg = df.groupby("region", as_index=False).agg(revenue=("revenue", "sum"), target=("target", "sum"))
    reg["achievement_pct"] = (reg["revenue"] / reg["target"] * 100).round(2)
    reg = reg.sort_values("revenue")
    f = px.bar(reg, x="revenue", y="region", orientation="h", text="achievement_pct",
               title="Revenue by region (label = % of target)")
    f.update_traces(marker_color=NAVY, texttemplate="%{text}%")
    f.update_layout(height=340, margin=dict(t=50, b=10))
    l.plotly_chart(f, width="stretch")

    sel = r.selectbox("Top products in region", ["All regions"] + sorted(df["region"].unique()))
    pdata = df if sel == "All regions" else df[df["region"] == sel]
    top = pdata.groupby("product_id", as_index=False)["revenue"].sum().nlargest(10, "revenue").sort_values("revenue")
    f = px.bar(top, x="revenue", y="product_id", orientation="h", title=f"Top 10 products - {sel}")
    f.update_traces(marker_color=ORANGE)
    f.update_layout(height=340, margin=dict(t=50, b=10))
    r.plotly_chart(f, width="stretch")

    heat = df.pivot_table(index="region", columns="category", values="revenue", aggfunc="sum")
    f = px.imshow(heat / 1e6, text_auto=".1f", aspect="auto", color_continuous_scale="Blues",
                  title="Revenue (millions) - region × category")
    f.update_layout(height=320, margin=dict(t=50, b=10))
    st.plotly_chart(f, width="stretch")

# ------------------------------------------------------------------ reps
with tab3:
    g = df.groupby("rep_alias", as_index=False).agg(revenue=("revenue", "sum"), target=("target", "sum"),
                                                    lines=("row_id", "count"))
    g["achievement_pct"] = (g["revenue"] / g["target"] * 100).round(2)
    g = g.sort_values("achievement_pct")
    g["status"] = g["achievement_pct"].apply(lambda v: "At/above target" if v >= 100 else "Below target")
    f = px.bar(g, x="achievement_pct", y="rep_alias", orientation="h", color="status",
               color_discrete_map={"At/above target": GREEN, "Below target": RED},
               title="Target achievement by rep (%)")
    f.add_vline(x=100, line_dash="dash")
    f.update_xaxes(range=[max(0, g["achievement_pct"].min() - 2), g["achievement_pct"].max() + 1])
    f.update_layout(height=560, margin=dict(t=50, b=10), legend=dict(orientation="h", y=1.07))
    st.plotly_chart(f, width="stretch")
    st.dataframe(g.sort_values("achievement_pct", ascending=False).reset_index(drop=True),
                 width="stretch", hide_index=True)

# ------------------------------------------------------------------ anomalies
with tab4:
    an = df[df["anomaly_flag"]]
    st.write(f"**{len(an):,}** flagged lines ({len(an) / len(df) * 100:.2f}% of the selection). "
             "Rules: ≤2 units, units far above the seasonal norm, or revenue below 75% of target.")
    if an.empty:
        st.info("No anomalies in the current selection.")
    else:
        cnt = an["anomaly_type"].value_counts().reset_index()
        cnt.columns = ["type", "lines"]
        st.plotly_chart(px.bar(cnt, x="type", y="lines", title="Anomalies by type").update_traces(marker_color=RED),
                        width="stretch")
        st.dataframe(an[["date", "region", "rep_alias", "product_id", "category", "units_sold", "revenue",
                         "target", "achievement_pct", "anomaly_type"]].sort_values("date", ascending=False),
                     width="stretch", hide_index=True)

# ------------------------------------------------------------------ data
with tab5:
    st.dataframe(df.sort_values("date", ascending=False), width="stretch", hide_index=True)
    st.download_button("Download filtered data (CSV)", df.to_csv(index=False).encode("utf-8"),
                       "sales_filtered.csv", "text/csv")
