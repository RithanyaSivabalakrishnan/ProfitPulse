"""
Shared definitions
ProfitPulse — Superstore Sales Analytics

One place for the business definitions every module relies on, so Python and the
Power BI measures (powerbi/DAX_Measures.md) always mean the same thing.

Why this file exists: an earlier version counted orders by order_id in one
module and by a composite key in another, so the pipeline report and the
dashboard disagreed (25,035 vs 25,754 orders).
"""

import pandas as pd

# order_id is reused across different customers and dates in this dataset,
# so a real order is identified by all three columns together.
ORDER_KEY = ["order_id", "order_date", "customer_name"]

# product_id is reused for different products, so a product is id + name.
PRODUCT_KEY = ["product_id", "product_name"]

# "Deep discount": above this, order lines lose money on average.
DEEP_DISCOUNT = 0.20


def count_orders(df: pd.DataFrame) -> int:
    """Number of real orders (same as the DAX measure [Total Orders])."""
    return int(df[ORDER_KEY].drop_duplicates().shape[0])


def kpi_summary(df: pd.DataFrame) -> dict:
    """Headline KPIs, defined exactly like the DAX measures of the same name."""
    sales, profit = df["sales"].sum(), df["profit"].sum()
    orders = count_orders(df)
    order_profit = df.groupby(ORDER_KEY)["profit"].sum()
    deep = df["discount"] > DEEP_DISCOUNT
    return {
        "Total Sales": round(float(sales), 4),
        "Total Profit": round(float(profit), 4),
        "Total Orders": orders,
        "Customers": int(df["customer_name"].nunique()),
        "AOV": round(float(sales / orders), 4),
        "Profit Margin %": round(float(profit / sales * 100), 4),
        "Profitable Orders %": round(float((order_profit > 0).mean() * 100), 4),
        "Loss-Making Lines %": round(float((df["profit"] < 0).mean() * 100), 4),
        "Sales per Customer": round(float(sales / df["customer_name"].nunique()), 4),
        "Profit on Deep Discounts": round(float(df.loc[deep, "profit"].sum()), 4),
        "Deep Discount Lines %": round(float(deep.mean() * 100), 4),
    }
