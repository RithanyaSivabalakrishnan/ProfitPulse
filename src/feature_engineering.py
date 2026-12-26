"""
Module 3: Monthly Sales Series
ProfitPulse — Superstore Sales Analytics

Builds the monthly sales series used by the forecast (output/monthly_sales.csv).

Earlier versions also exported a cohort matrix, category metrics, a KPI table and
lag features. None of them were used: the cohort matrix wasn't meaningful (all
customers first appear in 2011), and category metrics and KPIs are now DAX
measures in Power BI. Unused outputs were removed so every file has a purpose.
"""

import logging
import os

import pandas as pd

from definitions import ORDER_KEY

logger = logging.getLogger(__name__)


def build_monthly_sales(df: pd.DataFrame) -> pd.DataFrame:
    """One row per month: sales, profit, orders and quantity."""
    df = df.copy()
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["year_month"] = df["order_date"].dt.to_period("M")
    orders = df.drop_duplicates(ORDER_KEY).groupby("year_month").size().rename("Orders")
    monthly = (
        df.groupby("year_month")
        .agg(Sales=("sales", "sum"), Profit=("profit", "sum"), Quantity=("quantity", "sum"))
        .join(orders)
        .reset_index()
        .sort_values("year_month")
    )
    monthly.insert(0, "YearMonth", monthly.pop("year_month").astype(str))
    logger.info(f"Monthly series: {len(monthly)} months")
    return monthly


def engineer_features(df_clean: pd.DataFrame, output_dir: str = "output") -> dict:
    os.makedirs(output_dir, exist_ok=True)
    monthly = build_monthly_sales(df_clean)
    monthly.to_csv(os.path.join(output_dir, "monthly_sales.csv"), index=False)
    return {"monthly_sales": monthly}
