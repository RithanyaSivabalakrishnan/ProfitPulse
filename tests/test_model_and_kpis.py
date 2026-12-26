"""Tests for shared definitions, discount bands and the star schema."""

import numpy as np
import pandas as pd

from definitions import count_orders, kpi_summary
from star_schema import add_discount_band, build_star_schema
from conftest import make_lines


def test_reused_order_id_counts_as_separate_orders():
    # The same order_id for two customers on two dates is two orders.
    df = pd.DataFrame({
        "order_id": ["AG-2012-2220", "AG-2012-2220", "AG-2012-2220"],
        "order_date": ["2012-01-01", "2012-01-01", "2012-06-01"],
        "customer_name": ["A", "A", "B"],
    })
    assert count_orders(df) == 2


def test_profitable_orders_uses_the_order_total(lines):
    # One order with a +10 line and a -20 line lost money overall.
    df = lines.iloc[:2].copy()
    df["order_id"] = "X-1"
    df["customer_name"] = "A"
    df["profit"] = [10.0, -20.0]
    assert kpi_summary(df)["Profitable Orders %"] == 0


def test_discount_band_edges():
    # Each band includes its upper edge: 20% is "10-20%", 20.2% is "20-30%".
    df = pd.DataFrame({"discount": [0.0, 0.1, 0.2, 0.202, 0.5, 0.85]})
    out = add_discount_band(df)
    assert out["discount_band"].tolist() == ["0%", "Up to 10%", "10-20%", "20-30%", "40-50%", "Over 50%"]
    assert out["discount_band_order"].tolist() == [1, 2, 3, 4, 6, 7]


def test_star_schema_keeps_every_line_and_dollar():
    df = make_lines()
    tables = build_star_schema(df)
    fact = tables["fact_sales"]
    assert len(fact) == len(df)
    assert np.isclose(fact["sales"].sum(), df["sales"].sum())


def test_reused_product_id_gets_two_product_keys():
    df = make_lines(n=40)
    df["product_id"] = "FUR-BO-10000087"                     # one ID…
    df["product_name"] = ["Dania Bookcase", "Sauder Shelf"] * 20  # …two different products
    dim = build_star_schema(df)["dim_product"]
    assert len(dim) == 2 and dim["product_key"].is_unique


def test_every_fact_key_exists_in_its_dimension():
    tables = build_star_schema(make_lines())
    fact = tables["fact_sales"]
    for key, dim in [("product_key", "dim_product"), ("customer_key", "dim_customer"), ("geo_key", "dim_geography")]:
        assert fact[key].isin(tables[dim][key]).all()
