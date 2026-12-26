"""Tests for loading and cleaning: each one guards a bug that was found and fixed."""

import pandas as pd
import pytest

from data_cleaning import flag_outliers_iqr, parse_dates, remove_duplicates, validate
from data_loader import load_data


def test_dates_are_read_day_first():
    # The source writes 6 January 2011 as "6/1/2011". Reading it month-first
    # was the bug that dropped 31,223 rows.
    df = pd.DataFrame({"order_date": ["6/1/2011", "25/1/2011"], "ship_date": ["8/1/2011", "28/1/2011"]})
    out = parse_dates(df)
    assert out["order_date"].tolist() == [pd.Timestamp("2011-01-06"), pd.Timestamp("2011-01-25")]


def test_unreadable_date_stops_the_pipeline():
    # A date that doesn't match the format must raise, not be dropped silently.
    df = pd.DataFrame({"order_date": ["6/1/2011", "1/13/2011"], "ship_date": ["8/1/2011", "8/1/2011"]})
    with pytest.raises(ValueError, match="don't match"):
        parse_dates(df)


def test_shipping_before_ordering_stops_the_pipeline():
    df = pd.DataFrame({"order_date": ["10/1/2011"], "ship_date": ["8/1/2011"]})
    with pytest.raises(ValueError, match="ship before"):
        parse_dates(df)


def test_thousands_separator_is_read_as_a_number(tmp_path):
    # "1,648" used to become blank and then be replaced by the median.
    csv = tmp_path / "orders.csv"
    csv.write_text('sales,quantity,discount,profit,shipping_cost\n"1,648",1,0,10,5\n85,2,0,3,1\n')
    df = load_data(str(csv))
    assert df["sales"].tolist() == [1648, 85]


def test_text_in_a_number_column_raises(tmp_path):
    csv = tmp_path / "orders.csv"
    csv.write_text("sales,quantity,discount,profit,shipping_cost\nabc,1,0,10,5\n")
    with pytest.raises(ValueError, match="not numeric"):
        load_data(str(csv))


def test_outliers_are_flagged_not_removed(lines):
    lines.loc[0, "profit"] = -50_000  # an extreme loss: exactly what the analysis needs to see
    out, report = flag_outliers_iqr(lines.copy())
    assert len(out) == len(lines)
    assert bool(out.loc[0, "is_outlier_profit"]) is True
    assert report["profit"]["outliers_flagged"] >= 1


def test_repeated_product_in_an_order_is_kept(lines):
    # Same order, same product, different quantity = two real order lines.
    repeat = lines.iloc[[0]].copy()
    repeat["quantity"] = 9
    df = pd.concat([lines, repeat], ignore_index=True)
    out, exact, repeated = remove_duplicates(df)
    assert len(out) == len(df)
    assert (exact, repeated) == (0, 1)


def test_exact_duplicate_rows_are_removed(lines):
    df = pd.concat([lines, lines.iloc[[0]]], ignore_index=True)
    out, exact, _ = remove_duplicates(df)
    assert exact == 1 and len(out) == len(lines)


def test_validation_catches_lost_rows(lines):
    with pytest.raises(AssertionError, match="Rows were lost"):
        validate(lines, lines.iloc[1:], exact_dupes=0)
