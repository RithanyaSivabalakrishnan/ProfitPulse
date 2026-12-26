"""Shared test setup: make src/ importable and build small example tables."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def make_lines(n: int = 40, **overrides) -> pd.DataFrame:
    """A small, realistic order-line table: n similar lines of one product type.

    Every column the pipeline needs is present. Pass keyword arguments to
    override a column for all rows, e.g. make_lines(discount=0.2).
    """
    data = {
        "order_id": [f"US-2014-{i:06d}" for i in range(n)],
        "order_date": pd.Timestamp("2014-03-01"),
        "ship_date": pd.Timestamp("2014-03-05"),
        "ship_mode": "Standard Class",
        "customer_name": [f"Customer {i % 5}" for i in range(n)],
        "segment": "Consumer",
        "state": "Texas",
        "country": "United States",
        "market": "US",
        "region": "Central",
        "product_id": [f"OFF-PA-{i % 4:08d}" for i in range(n)],
        "category": "Office Supplies",
        "sub_category": "Paper",
        "product_name": [f"Paper {i % 4}" for i in range(n)],
        "sales": [100.0 + i for i in range(n)],
        "quantity": 2,
        "discount": 0.0,
        "profit": [(100.0 + i) * (0.40 + (i % 5) * 0.01) for i in range(n)],
        "shipping_cost": [(100.0 + i) * (0.10 + (i % 3) * 0.005) for i in range(n)],
        "order_priority": "Medium",
        "days_to_ship": 4,
        "is_outlier_sales": False,
        "is_outlier_profit": False,
    }
    data.update(overrides)
    return pd.DataFrame(data)


@pytest.fixture
def lines() -> pd.DataFrame:
    return make_lines()
