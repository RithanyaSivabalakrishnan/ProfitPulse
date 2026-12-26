"""
Module 6: Pareto Analysis and KPIs
ProfitPulse — Superstore Sales Analytics

- Product Pareto: what share of sales comes from the top 20% of products?
- Sub-category Pareto: the same chart as the Products page in Power BI.
- KPI summary: the headline numbers for master_report.md, using the shared
  definitions in definitions.py, so they match the dashboard exactly.
"""

import logging
import math
import os

import pandas as pd
import plotly.graph_objects as go

from definitions import ORDER_KEY, PRODUCT_KEY, kpi_summary

logger = logging.getLogger(__name__)


def pareto_products(df: pd.DataFrame) -> tuple:
    """Rank products by sales. Returns (ranked table, top-20% share of sales in %).

    Products are identified by id + name (product_id alone is reused).
    The top 20% count is rounded UP, the same as the DAX measure
    [Top 20% Products Sales Share].
    """
    ranked = (
        df.groupby(PRODUCT_KEY)
        .agg(Sales=("sales", "sum"), Profit=("profit", "sum"),
             Category=("category", "first"), Sub_Category=("sub_category", "first"))
        .reset_index()
        .query("Sales > 0")
        .sort_values("Sales", ascending=False)
        .reset_index(drop=True)
    )
    total = ranked["Sales"].sum()
    ranked["Rank"] = range(1, len(ranked) + 1)
    ranked["Cumulative_Sales_Pct"] = (ranked["Sales"].cumsum() / total * 100).round(2)
    top_n = math.ceil(len(ranked) * 0.2)
    ranked["Is_Top_20_Pct"] = ranked["Rank"] <= top_n
    share = round(ranked.head(top_n)["Sales"].sum() / total * 100, 4)
    logger.info(f"Top 20% of products ({top_n:,} of {len(ranked):,}) = {share:.1f}% of sales")
    return ranked, share


def pareto_sub_categories(df: pd.DataFrame) -> pd.DataFrame:
    """Sub-categories by sales with cumulative share (matches [Cumulative Sales %])."""
    sub = (df.groupby("sub_category").agg(Sales=("sales", "sum"), Profit=("profit", "sum"))
             .sort_values("Sales", ascending=False).reset_index())
    sub["Cumulative_Sales_Pct"] = (sub["Sales"].cumsum() / sub["Sales"].sum() * 100).round(1)
    sub["Profit_Margin_Pct"] = (sub["Profit"] / sub["Sales"] * 100).round(1)
    return sub


def create_pareto_chart(sub: pd.DataFrame, output_path: str) -> None:
    fig = go.Figure()
    fig.add_trace(go.Bar(x=sub["sub_category"], y=sub["Sales"], name="Sales", marker_color="#3f6773"))
    fig.add_trace(go.Scatter(x=sub["sub_category"], y=sub["Cumulative_Sales_Pct"], name="Cumulative %",
                             yaxis="y2", mode="lines+markers", line=dict(color="#d4a72c", width=2.5)))
    fig.update_layout(
        title="Sales concentration by sub-category (Pareto)", template="plotly_white",
        yaxis=dict(title="Sales", tickprefix="$"),
        yaxis2=dict(title="Cumulative share", overlaying="y", side="right", range=[0, 105], ticksuffix="%"),
        width=1200, height=520, legend=dict(orientation="h", y=-0.2),
    )
    try:
        fig.write_image(output_path)
        logger.info(f"Chart saved: {output_path}")
    except Exception as e:
        logger.warning(f"PNG export failed ({e}); saving HTML instead.")
        fig.write_html(output_path.replace(".png", ".html"))


def run_pareto_analysis(cleaned_path: str = "output/cleaned_superstore.csv", output_dir: str = "output") -> dict:
    os.makedirs(output_dir, exist_ok=True)
    df = pd.read_csv(cleaned_path, parse_dates=["order_date"])

    products, top20_share = pareto_products(df)
    products.to_csv(os.path.join(output_dir, "pareto_products.csv"), index=False)

    sub = pareto_sub_categories(df)
    sub.to_csv(os.path.join(output_dir, "pareto_sub_categories.csv"), index=False)
    create_pareto_chart(sub, os.path.join(output_dir, "pareto_sub_categories.png"))

    kpi = kpi_summary(df)
    kpi["Top 20% Products Sales Share %"] = top20_share
    pd.DataFrame([kpi]).to_csv(os.path.join(output_dir, "kpi_summary.csv"), index=False)
    logger.info(f"KPIs: sales ${kpi['Total Sales']:,.0f}, orders {kpi['Total Orders']:,}, "
                f"AOV ${kpi['AOV']:,.2f}, margin {kpi['Profit Margin %']:.1f}%")
    return {"kpi": kpi}
