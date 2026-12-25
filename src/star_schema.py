"""
Module 3b: Star Schema Export
ProfitPulse — Superstore Sales Analytics

Splits the cleaned flat table into a star schema for Power BI:

    fact_sales      one row per order line: keys + numbers (sales, profit, ...)
    dim_product     one row per product      (product_key)
    dim_customer    one row per customer     (customer_key)
    dim_geography   one row per location     (geo_key)
    fact_forecast   one row per month: ARIMA forecast + confidence interval

The Date table is NOT exported here: it is built in Power BI with DAX so it
always covers every day, and can be marked as the model's date table.

Why surrogate keys (1, 2, 3 ...) instead of the source IDs?
In this dataset the source IDs are not unique:
  - the same product_id is used for different products  -> key on id + name
  - the same order_id is used for different orders       -> key on id + date + customer
"""

import logging
import os

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def _make_dimension(df: pd.DataFrame, natural_key: list, attributes: list, key_name: str) -> pd.DataFrame:
    """Build a dimension: one row per unique natural key, numbered 1..n."""
    dim = (
        df[natural_key + [a for a in attributes if a not in natural_key]]
        .drop_duplicates(subset=natural_key)
        .sort_values(natural_key)
        .reset_index(drop=True)
    )
    dim.insert(0, key_name, np.arange(1, len(dim) + 1))
    assert dim[key_name].is_unique and not dim.duplicated(subset=natural_key).any()
    return dim


# Discount bands: (lower, upper] -> label. Each band includes its upper edge,
# so a 20% discount falls in "10-20%" and 20.2% falls in "20-30%".
DISCOUNT_BINS = [-0.001, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 1.0]
DISCOUNT_LABELS = ["0%", "Up to 10%", "10-20%", "20-30%", "30-40%", "40-50%", "Over 50%"]


def add_discount_band(df: pd.DataFrame) -> pd.DataFrame:
    """Group the raw discount into bands for charts.

    Done here (upstream) rather than as a DAX calculated column: a value that
    never changes with filters belongs in the data preparation step, so the
    Power BI model stays simple. discount_band_order lets Power BI sort the
    bands in numeric order instead of alphabetically.
    """
    df["discount_band"] = pd.cut(df["discount"], DISCOUNT_BINS, labels=DISCOUNT_LABELS).astype(str)
    df["discount_band_order"] = df["discount_band"].map({b: i for i, b in enumerate(DISCOUNT_LABELS, 1)})
    assert df["discount_band_order"].notna().all(), "A discount fell outside the bands!"
    return df


def build_star_schema(df: pd.DataFrame) -> dict:
    from anomaly_detection import flag_anomalies

    df = add_discount_band(df.copy())
    df = flag_anomalies(df)

    dim_product = _make_dimension(
        df, ["product_id", "product_name"], ["category", "sub_category"], "product_key")
    dim_customer = _make_dimension(
        df, ["customer_name"], ["segment"], "customer_key")
    dim_geography = _make_dimension(
        df, ["country", "state", "region", "market"], [], "geo_key")

    # Attach the surrogate keys to every order line.
    df = (df.merge(dim_product[["product_key", "product_id", "product_name"]], on=["product_id", "product_name"])
            .merge(dim_customer[["customer_key", "customer_name"]], on="customer_name")
            .merge(dim_geography[["geo_key", "country", "state", "region", "market"]],
                   on=["country", "state", "region", "market"]))

    # A real order = order_id + order_date + customer (order_id alone is reused).
    order_cols = ["order_id", "order_date", "customer_name"]
    df["order_key"] = df.groupby(order_cols, sort=True).ngroup() + 1

    df = df.sort_values(["order_date", "order_key"]).reset_index(drop=True)
    df["line_id"] = np.arange(1, len(df) + 1)

    fact_sales = df[[
        "line_id", "order_key", "order_id", "order_date", "ship_date",
        "product_key", "customer_key", "geo_key",
        "ship_mode", "order_priority",
        "sales", "quantity", "discount", "profit", "shipping_cost", "days_to_ship",
        "discount_band", "discount_band_order",
        "is_outlier_sales", "is_outlier_profit",
        # New columns go at the END, so existing column positions don't move.
        "is_anomaly", "anomaly_type", "anomaly_reason", "anomaly_score",
    ]]

    logger.info(
        f"Star schema: {len(fact_sales):,} order lines, {fact_sales['order_key'].nunique():,} orders "
        f"(vs {df['order_id'].nunique():,} distinct order_ids), {len(dim_product):,} products, "
        f"{len(dim_customer):,} customers, {len(dim_geography):,} locations"
    )
    return {
        "fact_sales": fact_sales,
        "dim_product": dim_product,
        "dim_customer": dim_customer,
        "dim_geography": dim_geography,
    }


def build_forecast_fact(forecast_path: str) -> pd.DataFrame:
    """Monthly forecast table that joins to the Date table on month_start.

    For past months, Forecast is the model's 1-month-ahead backtest forecast
    (blank for the first 24 months, which the model needs as history).
    """
    fc = pd.read_csv(forecast_path)
    fc = fc.rename(columns={"YearMonth": "month_start"})
    fc["month_start"] = pd.to_datetime(fc["month_start"])
    return fc[["month_start", "Forecast", "Lower_CI", "Upper_CI", "Is_Forecast"]]


def export_star_schema(df_clean: pd.DataFrame, output_dir: str = "output", forecast_path: str = None) -> dict:
    model_dir = os.path.join(output_dir, "model")
    os.makedirs(model_dir, exist_ok=True)

    tables = build_star_schema(df_clean)
    if forecast_path and os.path.exists(forecast_path):
        tables["fact_forecast"] = build_forecast_fact(forecast_path)

    # Reconciliation: the fact table must add up to the cleaned data.
    assert len(tables["fact_sales"]) == len(df_clean), "Order lines lost building the fact table!"
    assert np.isclose(tables["fact_sales"]["sales"].sum(), df_clean["sales"].sum()), "Sales changed!"

    for name, table in tables.items():
        table.to_csv(os.path.join(model_dir, f"{name}.csv"), index=False)
        logger.info(f"  Saved model/{name}.csv ({len(table):,} rows)")
    return tables