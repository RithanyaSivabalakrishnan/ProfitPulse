"""
Module 5: Anomaly Detection
ProfitPulse — Superstore Sales Analytics

An anomaly is an order line that is unusual COMPARED WITH SIMILAR LINES,
and every flag comes with a reason a person can check.

Three kinds:

1. Data error: a value that should be impossible (sales <= 0, shipping cost
   above the sale, ships before it was ordered, ...). Check the source data.

2. Unusual margin: the line's profit margin is far from other lines of the
   same sub-category at the same discount. Discount and product type explain
   most of the variation in margin, so a line that differs from its peers
   after accounting for both is worth a look (pricing or cost error?).

3. Unusual shipping cost: shipping cost as a share of sales is far from other
   lines with the same ship mode and order priority.

What is NOT an anomaly: a loss-making line. 24% of lines lose money, mostly
because of deep discounts. That's a pattern (see the Discounts page), not
something unusual.

"Far from peers" uses a robust z-score:
    z = (value − peer median) / (1.4826 × peer MAD)
MAD = median absolute deviation. Median and MAD aren't pulled around by the
extreme values we're trying to find, unlike mean and standard deviation.
The 1.4826 factor puts z on the same scale as a normal z-score. |z| > 3.5 is
the cut-off recommended by Iglewicz & Hoaglin for this "modified z-score".

Why not Isolation Forest (the previous version): it scores how isolated a
point is, but can't say WHY. A flag nobody can explain is a flag nobody acts on.
"""

import logging
import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go

logger = logging.getLogger(__name__)

Z_THRESHOLD = 3.5
MIN_PEERS = 30   # don't judge a line against fewer than 30 similar lines

MARGIN_PEERS = ["sub_category", "discount"]
SHIPPING_PEERS = ["ship_mode", "order_priority"]


def robust_z(values: pd.Series) -> pd.Series:
    """Modified z-score using median and MAD. 0 when all peers are identical."""
    median = values.median()
    mad = (values - median).abs().median()
    if mad == 0 or np.isnan(mad):
        return pd.Series(0.0, index=values.index)
    return (values - median) / (1.4826 * mad)


def _peer_check(df: pd.DataFrame, value: pd.Series, peers: list) -> tuple:
    """Robust z of `value` within peer groups. Returns (z, peer median, enough peers?)."""
    grouped = value.groupby([df[c] for c in peers])
    z = grouped.transform(robust_z)
    median = grouped.transform("median")
    enough = grouped.transform("size") >= MIN_PEERS
    return z.where(enough, 0.0), median, enough


def flag_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    """Add is_anomaly, anomaly_type and anomaly_reason columns to an order-line table."""
    df = df.copy()
    valid_sales = df["sales"] > 0

    # 1. Data errors ---------------------------------------------------------
    rules = {
        "sales is zero or negative": df["sales"] <= 0,
        "quantity is zero or negative": df["quantity"] <= 0,
        "discount outside 0–100%": (df["discount"] < 0) | (df["discount"] >= 1),
        "ships before it was ordered": df["days_to_ship"] < 0,
        "profit is larger than the sale": df["profit"] > df["sales"],
        "shipping costs more than the sale": df["shipping_cost"] > df["sales"],
    }
    error_reason = pd.Series("", index=df.index)
    for text, mask in rules.items():
        error_reason = error_reason.where(~mask | (error_reason != ""), "Data error: " + text)
        if mask.any():
            logger.info(f"  Data error '{text}': {int(mask.sum())} line(s)")
    is_error = error_reason != ""

    # 2. Unusual margin ------------------------------------------------------
    margin = (df["profit"] / df["sales"]).where(valid_sales)
    z_m, med_m, enough_m = _peer_check(df[valid_sales], margin[valid_sales], MARGIN_PEERS)
    z_m, med_m = z_m.reindex(df.index, fill_value=0.0), med_m.reindex(df.index)
    is_margin = (z_m.abs() > Z_THRESHOLD) & ~is_error

    # 3. Unusual shipping cost -----------------------------------------------
    ship = (df["shipping_cost"] / df["sales"]).where(valid_sales)
    z_s, med_s, _ = _peer_check(df[valid_sales], ship[valid_sales], SHIPPING_PEERS)
    z_s, med_s = z_s.reindex(df.index, fill_value=0.0), med_s.reindex(df.index)
    is_ship = (z_s.abs() > Z_THRESHOLD) & ~is_error & ~is_margin

    skipped = int((~enough_m).sum())
    if skipped:
        logger.info(f"  {skipped} lines have fewer than {MIN_PEERS} margin peers and weren't judged")

    # Reasons ----------------------------------------------------------------
    margin_reason = (
        "Margin " + (margin * 100).round(0).astype("Int64").astype(str) + "% vs typical "
        + (med_m * 100).round(0).astype("Int64").astype(str) + "% for "
        + df["sub_category"] + " at " + (df["discount"] * 100).round(1).astype(str).str.replace(".0", "", regex=False)
        + "% discount"
    )
    ship_reason = (
        "Shipping cost " + (ship * 100).round(0).astype("Int64").astype(str) + "% of sales vs typical "
        + (med_s * 100).round(0).astype("Int64").astype(str) + "% for " + df["ship_mode"]
        + ", " + df["order_priority"] + " priority"
    )

    df["anomaly_type"] = np.select(
        [is_error, is_margin, is_ship], ["Data error", "Unusual margin", "Unusual shipping cost"], default="")
    df["anomaly_reason"] = np.select(
        [is_error, is_margin, is_ship], [error_reason, margin_reason, ship_reason], default="")
    # How unusual the line is: distance from its peers in robust z units (higher = more unusual).
    # The direction (above or below typical) is in anomaly_reason.
    df["anomaly_score"] = np.abs(np.select([is_margin, is_ship], [z_m, z_s], default=0.0)).round(1)
    df["is_anomaly"] = df["anomaly_type"] != ""
    return df


def create_anomaly_chart(df: pd.DataFrame, output_path: str) -> None:
    """Discount vs margin, with each kind of anomaly highlighted."""
    plot = df[df["sales"] > 0].assign(margin=lambda d: d["profit"] / d["sales"])
    normal = plot[~plot["is_anomaly"]].sample(min(8000, (~plot["is_anomaly"]).sum()), random_state=1)
    fig = go.Figure()
    fig.add_trace(go.Scattergl(x=normal["discount"], y=normal["margin"], mode="markers",
                               name="Normal (sample)", marker=dict(color="#b8c4c8", size=4, opacity=0.5)))
    colours = {"Unusual margin": "#c0392b", "Unusual shipping cost": "#e67e22", "Data error": "#000000"}
    for kind, colour in colours.items():
        sub = plot[plot["anomaly_type"] == kind]
        if len(sub):
            fig.add_trace(go.Scattergl(x=sub["discount"], y=sub["margin"], mode="markers", name=kind,
                                       text=sub["anomaly_reason"], marker=dict(color=colour, size=6)))
    fig.update_layout(title="Anomalies: discount vs margin", template="plotly_white",
                      xaxis=dict(title="Discount", tickformat=".0%"),
                      yaxis=dict(title="Profit margin", tickformat=".0%", range=[-3, 1]),
                      width=1100, height=550)
    try:
        fig.write_image(output_path)
        logger.info(f"Chart saved: {output_path}")
    except Exception as e:
        logger.warning(f"PNG export failed ({e}); saving HTML instead.")
        fig.write_html(output_path.replace(".png", ".html"))


def run_anomaly_detection(cleaned_path: str = "output/cleaned_superstore.csv", output_dir: str = "output") -> dict:
    os.makedirs(output_dir, exist_ok=True)
    logger.info("=" * 60)
    logger.info("Starting Anomaly Detection")
    logger.info("=" * 60)

    df = flag_anomalies(pd.read_csv(cleaned_path))
    flagged = df[df["is_anomaly"]].sort_values("anomaly_score", ascending=False)
    anomaly_path = os.path.join(output_dir, "anomalies.csv")
    flagged.to_csv(anomaly_path, index=False)
    create_anomaly_chart(df, os.path.join(output_dir, "anomaly_scatter.png"))

    by_type = flagged["anomaly_type"].value_counts().to_dict()
    total = int(df["is_anomaly"].sum())
    logger.info(f"Flagged {total:,} of {len(df):,} lines ({total / len(df):.1%}): {by_type}")
    return {
        "total_anomalies": total,
        "pct_anomalous": round(total / len(df) * 100, 2),
        "anomalies_by_type": by_type,
        "anomaly_csv": anomaly_path,
    }
