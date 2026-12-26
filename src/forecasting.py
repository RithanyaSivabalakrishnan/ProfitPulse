"""
Module 4: Sales Forecasting
ProfitPulse — Superstore Sales Analytics

Forecasts total monthly sales 3 months ahead.

Instead of assuming one model is right, this module:
  1. defines several candidate models, from very simple baselines to SARIMA / ETS,
  2. tests each one with a ROLLING BACKTEST: pretend it's an earlier month,
     forecast the next 3 months, compare with what actually happened, and
     repeat for every possible starting month,
  3. picks the model with the lowest average error (MAPE),
  4. builds the 95% interval from that model's own backtest errors.

Why a backtest over many windows: a single 3-month test can be lucky or
unlucky. Averaging over ~20 windows gives a far more reliable score.

Why baselines: a model is only useful if it beats a simple rule like
"same month as last year". Without that comparison, an error figure
on its own means nothing.
"""

import logging
import os
import warnings

import numpy as np
import pandas as pd
import plotly.graph_objects as go

logger = logging.getLogger(__name__)

HORIZON = 3            # months ahead to forecast
MIN_TRAIN = 24         # seasonal models need at least 2 full years


# ─────────────────────────────────────────────────────────────────────────────
# Candidate models: each takes a training series and returns `h` forecasts
# ─────────────────────────────────────────────────────────────────────────────
def naive(train: pd.Series, h: int) -> np.ndarray:
    """Repeat the last month. The simplest possible baseline."""
    return np.repeat(train.iloc[-1], h)


def seasonal_naive(train: pd.Series, h: int) -> np.ndarray:
    """Same month last year."""
    return train.iloc[-12:].values[:h]


def seasonal_naive_growth(train: pd.Series, h: int) -> np.ndarray:
    """Same month last year × growth of the last 12 months vs the 12 before."""
    growth = train.iloc[-12:].sum() / train.iloc[-24:-12].sum()
    return train.iloc[-12:].values[:h] * growth


def arima(train: pd.Series, h: int) -> np.ndarray:
    """The original model: non-seasonal ARIMA(2,1,2)."""
    from statsmodels.tsa.arima.model import ARIMA
    return ARIMA(train, order=(2, 1, 2)).fit().forecast(h).values


def sarima(train: pd.Series, h: int) -> np.ndarray:
    """Seasonal ARIMA (the classic 'airline' model)."""
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    model = SARIMAX(train, order=(0, 1, 1), seasonal_order=(0, 1, 1, 12))
    return model.fit(disp=False).forecast(h).values


def ets(train: pd.Series, h: int) -> np.ndarray:
    """Holt-Winters exponential smoothing: trend + multiplicative seasonality."""
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    model = ExponentialSmoothing(train, trend="add", seasonal="mul", seasonal_periods=12)
    return model.fit().forecast(h).values


MODELS = {
    "Naive (last month)": naive,
    "Seasonal naive (same month last year)": seasonal_naive,
    "Seasonal naive + growth": seasonal_naive_growth,
    "ARIMA(2,1,2)": arima,
    "SARIMA(0,1,1)(0,1,1,12)": sarima,
    "ETS (Holt-Winters)": ets,
}


# ─────────────────────────────────────────────────────────────────────────────
# Data
# ─────────────────────────────────────────────────────────────────────────────
def load_monthly_sales(filepath: str) -> pd.Series:
    """Load monthly_sales.csv as a monthly Series (month start dates)."""
    df = pd.read_csv(filepath)
    date_col = "YearMonth" if "YearMonth" in df.columns else df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col].astype(str).str[:7], format="%Y-%m")
    series = df.set_index(date_col).sort_index()["Sales" if "Sales" in df.columns else "sales"]
    series.index.freq = "MS"
    logger.info(f"Loaded {len(series)} months ({series.index[0]:%Y-%m} to {series.index[-1]:%Y-%m})")
    return series


# ─────────────────────────────────────────────────────────────────────────────
# Rolling backtest
# ─────────────────────────────────────────────────────────────────────────────
def backtest(series: pd.Series, model_fn, horizon: int = HORIZON) -> pd.DataFrame:
    """Forecast `horizon` months from every possible starting point.

    Returns one row per (window, step) with actual and forecast values.
    """
    rows = []
    for origin in range(MIN_TRAIN, len(series) - horizon + 1):
        train, actual = series.iloc[:origin], series.iloc[origin:origin + horizon]
        forecast = model_fn(train, horizon)
        for step, (month, a, f) in enumerate(zip(actual.index, actual.values, forecast), start=1):
            rows.append({"origin": series.index[origin - 1], "step": step,
                         "month": month, "actual": a, "forecast": f})
    return pd.DataFrame(rows)


def compare_models(series: pd.Series) -> tuple:
    """Backtest every model; return (comparison table, backtest of the best one)."""
    results, backtests = [], {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for name, fn in MODELS.items():
            bt = backtest(series, fn)
            err = bt["actual"] - bt["forecast"]
            results.append({
                "model": name,
                "MAPE_pct": round((err.abs() / bt["actual"]).mean() * 100, 1),
                "RMSE": round(float(np.sqrt((err ** 2).mean())), 0),
                "windows": bt["origin"].nunique(),
            })
            backtests[name] = bt
    table = pd.DataFrame(results).sort_values("MAPE_pct").reset_index(drop=True)
    for _, r in table.iterrows():
        logger.info(f"  {r['model']:40s} MAPE {r['MAPE_pct']:5.1f}%   RMSE ${r['RMSE']:>9,.0f}")
    best = table.iloc[0]["model"]
    logger.info(f"Best model: {best}")
    return table, best, backtests[best]


# ─────────────────────────────────────────────────────────────────────────────
# Final forecast
# ─────────────────────────────────────────────────────────────────────────────
def build_forecast(series: pd.Series, best: str, bt: pd.DataFrame) -> pd.DataFrame:
    """Fit the best model on all data and forecast HORIZON months ahead.

    The 95% interval comes from the backtest: for each step ahead (1, 2, 3
    months), how far off was the model, as a ratio actual / forecast? The
    2.5th and 97.5th percentiles of those ratios give the interval. This works
    the same way for every model, simple or complex.

    For past months, Forecast holds a 1-month-ahead forecast made using only
    the data before that month, so the chart shows how well the model would
    have tracked history.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        future = MODELS[best](series, HORIZON)
    future_index = pd.date_range(series.index[-1] + pd.DateOffset(months=1), periods=HORIZON, freq="MS")

    ratio = bt["actual"] / bt["forecast"]
    lo = ratio.groupby(bt["step"]).quantile(0.025)
    hi = ratio.groupby(bt["step"]).quantile(0.975)

    history = pd.DataFrame({"YearMonth": series.index, "Sales": series.values})
    # 1-month-ahead forecast for every past month the model can predict
    # (needs MIN_TRAIN months of history first). Done separately from the
    # 3-month backtest so it runs right up to the last month.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        one_step = {series.index[t]: MODELS[best](series.iloc[:t], 1)[0]
                    for t in range(MIN_TRAIN, len(series))}
    history["Forecast"] = history["YearMonth"].map(one_step)
    history["Lower_CI"] = np.nan
    history["Upper_CI"] = np.nan
    history["Is_Forecast"] = False

    ahead = pd.DataFrame({
        "YearMonth": future_index,
        "Sales": np.nan,
        "Forecast": future,
        "Lower_CI": future * lo.values,
        "Upper_CI": future * hi.values,
        "Is_Forecast": True,
    })
    for _, r in ahead.iterrows():
        logger.info(f"  {r['YearMonth']:%Y-%m}: ${r['Forecast']:,.0f}  (95%: ${r['Lower_CI']:,.0f} – ${r['Upper_CI']:,.0f})")
    return pd.concat([history, ahead], ignore_index=True)


def create_forecast_chart(combined: pd.DataFrame, model_name: str, output_path: str) -> None:
    hist, fore = combined[~combined["Is_Forecast"]], combined[combined["Is_Forecast"]]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hist["YearMonth"], y=hist["Sales"], name="Actual sales",
                             line=dict(color="#1f4e5f", width=2.5)))
    fig.add_trace(go.Scatter(x=hist["YearMonth"], y=hist["Forecast"], name="Backtest (1 month ahead)",
                             line=dict(color="#8aa4ad", width=1.5, dash="dot")))
    fig.add_trace(go.Scatter(
        x=pd.concat([fore["YearMonth"], fore["YearMonth"].iloc[::-1]]),
        y=pd.concat([fore["Upper_CI"], fore["Lower_CI"].iloc[::-1]]),
        fill="toself", fillcolor="rgba(138,164,173,0.25)", line=dict(width=0), name="95% interval"))
    fig.add_trace(go.Scatter(x=fore["YearMonth"], y=fore["Forecast"], name="Forecast",
                             line=dict(color="#c0392b", width=2.5, dash="dash")))
    fig.update_layout(title=f"Monthly sales and {HORIZON}-month forecast ({model_name})",
                      template="plotly_white", yaxis_tickprefix="$", width=1200, height=500)
    try:
        fig.write_image(output_path)
        logger.info(f"Chart saved: {output_path}")
    except Exception as e:
        logger.warning(f"PNG export failed ({e}); saving HTML instead.")
        fig.write_html(output_path.replace(".png", ".html"))


# ─────────────────────────────────────────────────────────────────────────────
# Pipeline entry point
# ─────────────────────────────────────────────────────────────────────────────
def run_forecast(monthly_sales_path: str = "output/monthly_sales.csv", output_dir: str = "output") -> dict:
    os.makedirs(output_dir, exist_ok=True)
    logger.info("=" * 60)
    logger.info("Starting Forecasting Pipeline")
    logger.info("=" * 60)

    series = load_monthly_sales(monthly_sales_path)
    logger.info(f"Backtesting {len(MODELS)} models ({HORIZON}-month horizon, rolling origin)…")
    table, best, bt = compare_models(series)
    table.to_csv(os.path.join(output_dir, "forecast_model_comparison.csv"), index=False)

    combined = build_forecast(series, best, bt)
    forecast_path = os.path.join(output_dir, "monthly_forecast.csv")
    combined.to_csv(forecast_path, index=False)
    create_forecast_chart(combined, best, os.path.join(output_dir, "forecast.png"))

    best_row = table.iloc[0]
    baseline = table[table["model"] == "Seasonal naive (same month last year)"].iloc[0]
    return {
        "best_model": best,
        "best_mape_pct": float(best_row["MAPE_pct"]),
        "baseline_mape_pct": float(baseline["MAPE_pct"]),
        "windows": int(best_row["windows"]),
        "comparison": table,
        "forecast_csv": forecast_path,
    }
