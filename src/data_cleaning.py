"""
Module 2: Data Cleaning & Validation
ProfitPulse — Superstore Sales Analytics

Guiding rule: cleaning should FIX or FLAG data, never silently DELETE it.
Every step logs what it did, and the pipeline stops loudly if something
looks wrong, instead of quietly dropping rows.
"""

import logging
import os

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# The source file stores dates as day/month/year, e.g. "6/1/2011" = 6 January 2011.
# We state the format explicitly instead of letting pandas guess.
DATE_FORMAT = "%d/%m/%Y"


def parse_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Convert order_date / ship_date text into real dates.

    Any value that doesn't match DATE_FORMAT is an error, not something to drop:
    if many rows fail, the format is wrong, and dropping them hides that.
    """
    for col in ["order_date", "ship_date"]:
        df[col] = pd.to_datetime(df[col], format=DATE_FORMAT, errors="coerce")
        n_bad = int(df[col].isna().sum())
        if n_bad:
            raise ValueError(
                f"{col}: {n_bad:,} values don't match {DATE_FORMAT}. "
                "Check the date format before continuing."
            )
        logger.info(f"{col}: parsed {len(df):,} dates, {df[col].min().date()} to {df[col].max().date()}")

    # Sanity check: an order can't ship before it was placed.
    early = int((df["ship_date"] < df["order_date"]).sum())
    if early:
        raise ValueError(f"{early} rows ship before their order date — date parsing is wrong.")
    return df


def remove_duplicates(df: pd.DataFrame) -> tuple:
    """Remove rows that are identical in EVERY column.

    The same product can legitimately appear twice in one order (two separate
    order lines with different quantities), so order_id + product_id is not a
    safe duplicate key. We report those repeats but keep them.
    """
    exact = int(df.duplicated().sum())
    df = df.drop_duplicates()
    repeated_lines = int(df.duplicated(subset=["order_id", "product_id"]).sum())
    logger.info(f"Exact duplicate rows removed: {exact}")
    logger.info(f"Same product repeated within an order (kept, real order lines): {repeated_lines}")
    return df, exact, repeated_lines


def check_nulls(df: pd.DataFrame) -> dict:
    """Report missing values. We don't invent values (e.g. median-fill sales):
    a made-up sales figure is worse than a visible gap."""
    nulls = {c: int(n) for c, n in df.isna().sum().items() if n}
    if nulls:
        logger.warning(f"Missing values found: {nulls}")
    else:
        logger.info("No missing values.")
    return nulls


def flag_outliers_iqr(df: pd.DataFrame, columns=("sales", "profit"), multiplier: float = 3.0) -> tuple:
    """Mark extreme values with an is_outlier_<col> column, but keep the rows.

    Big losses and big orders are exactly what a profit analysis needs to see.
    The flag lets you filter them out of a chart if you choose to, without
    removing them from totals.
    """
    report = {}
    for col in columns:
        q1, q3 = df[col].quantile([0.25, 0.75])
        iqr = q3 - q1
        lower, upper = q1 - multiplier * iqr, q3 + multiplier * iqr
        flag = (df[col] < lower) | (df[col] > upper)
        df[f"is_outlier_{col}"] = flag
        report[col] = {
            "lower_bound": round(lower, 2),
            "upper_bound": round(upper, 2),
            "outliers_flagged": int(flag.sum()),
            "share_of_total_pct": round(df.loc[flag, col].sum() / df[col].sum() * 100, 1),
        }
        logger.info(f"  {col}: flagged {flag.sum():,} outliers outside [{lower:,.2f}, {upper:,.2f}]")
    return df, report


def add_calculated_columns(df: pd.DataFrame) -> pd.DataFrame:
    df["profit_ratio"] = np.where(df["sales"] != 0, (df["profit"] / df["sales"]).round(4), 0.0)
    df["days_to_ship"] = (df["ship_date"] - df["order_date"]).dt.days
    logger.info(
        f"days_to_ship: mean {df['days_to_ship'].mean():.1f}, "
        f"min {df['days_to_ship'].min()}, max {df['days_to_ship'].max()}"
    )
    return df


def validate(df_raw: pd.DataFrame, df: pd.DataFrame, exact_dupes: int) -> None:
    """Final checks: cleaning must not lose rows or money unexpectedly."""
    assert len(df) == len(df_raw) - exact_dupes, "Rows were lost during cleaning!"
    assert np.isclose(df["sales"].sum(), df_raw["sales"].sum()), "Total sales changed during cleaning!"
    assert df["days_to_ship"].between(0, 60).all(), "Shipping times look wrong — check date parsing."
    logger.info("✓ Validation passed: no rows or sales lost, shipping times plausible.")


def clean_data(df_raw: pd.DataFrame, output_path: str = "output/cleaned_superstore.csv") -> tuple:
    """Full cleaning pipeline. Returns (df_clean, quality_report)."""
    logger.info("=" * 60)
    logger.info("Starting Data Cleaning Pipeline")
    logger.info("=" * 60)

    df = df_raw.copy()
    df = parse_dates(df)
    df, exact_dupes, repeated_lines = remove_duplicates(df)
    nulls = check_nulls(df)
    df, outlier_report = flag_outliers_iqr(df)
    df = add_calculated_columns(df)
    validate(df_raw, df, exact_dupes)

    quality_report = {
        "raw_rows": len(df_raw),
        "clean_rows": len(df),
        "rows_removed": len(df_raw) - len(df),
        "duplicates_before": exact_dupes,
        "repeated_order_lines_kept": repeated_lines,
        "missing_values": nulls,
        "outlier_report": outlier_report,
        "new_columns": [c for c in df.columns if c not in df_raw.columns],
    }

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    logger.info(f"Saved: {output_path} ({len(df):,} rows × {len(df.columns)} columns)")
    return df, quality_report
