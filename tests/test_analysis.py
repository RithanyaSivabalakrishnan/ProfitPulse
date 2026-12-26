"""Tests for anomaly detection and forecasting."""

import numpy as np
import pandas as pd

from anomaly_detection import flag_anomalies, robust_z
from forecasting import MIN_TRAIN, backtest, seasonal_naive_growth
from conftest import make_lines


# ── Anomalies ────────────────────────────────────────────────────────────────
def test_robust_z_ignores_the_outlier_it_is_looking_for():
    values = pd.Series([10, 11, 9, 10, 12, 10, 1000])
    z = robust_z(values)
    assert abs(z.iloc[0]) < 1          # normal values stay near 0
    assert z.iloc[-1] > 100            # the extreme value stands out clearly


def test_robust_z_is_zero_when_all_values_are_equal():
    assert (robust_z(pd.Series([5.0, 5.0, 5.0])) == 0).all()


def test_typical_lines_are_not_flagged():
    out = flag_anomalies(make_lines())
    assert not out["is_anomaly"].any()


def test_loss_making_line_is_not_an_anomaly_if_its_peers_also_lose_money():
    # All peers at 60% discount lose about 50%: a pattern, not an anomaly.
    df = make_lines(discount=0.6)
    df["profit"] = df["sales"] * (-0.50 - (df.index % 5) * 0.01)
    out = flag_anomalies(df)
    assert not out["is_anomaly"].any()


def test_line_far_from_its_peers_is_flagged_with_a_reason():
    df = make_lines()
    df.loc[0, "profit"] = -0.30 * df.loc[0, "sales"]   # peers earn about +42%
    out = flag_anomalies(df)
    assert out.loc[0, "anomaly_type"] == "Unusual margin"
    assert out.loc[0, "anomaly_reason"].startswith("Margin -30% vs typical")
    assert out["is_anomaly"].sum() == 1


def test_zero_sale_is_a_data_error():
    df = make_lines()
    df.loc[3, ["sales", "profit"]] = [0, 0]
    out = flag_anomalies(df)
    assert out.loc[3, "anomaly_type"] == "Data error"


def test_lines_with_too_few_peers_are_not_judged():
    df = make_lines(n=10)
    df.loc[0, "profit"] = -0.30 * df.loc[0, "sales"]
    assert not flag_anomalies(df)["is_anomaly"].any()


# ── Forecasting ──────────────────────────────────────────────────────────────
def monthly(values):
    s = pd.Series(values, index=pd.date_range("2011-01-01", periods=len(values), freq="MS"), dtype=float)
    s.index.freq = "MS"
    return s


def test_seasonal_naive_growth_applies_last_years_growth():
    year1 = np.arange(1, 13) * 100.0
    series = monthly(np.concatenate([year1, year1 * 1.1]))   # year 2 = year 1 + 10%
    forecast = seasonal_naive_growth(series, 3)
    assert np.allclose(forecast, year1[:3] * 1.1 * 1.1)


def test_backtest_uses_every_possible_starting_month():
    series = monthly(np.arange(30) + 100.0)
    bt = backtest(series, seasonal_naive_growth, horizon=3)
    assert bt["origin"].nunique() == 30 - 3 - MIN_TRAIN + 1
    assert (bt.groupby("origin").size() == 3).all()
