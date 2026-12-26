"""
Module 7 / Main Orchestrator: main.py
ProfitPulse — Superstore Sales Analytics

Usage:
    python main.py --full        # Run full pipeline
    python main.py --clean       # Run only data cleaning
    python main.py --forecast    # Run only the forecast
    python main.py --anomaly     # Run only anomaly detection
    python main.py --pareto      # Run only Pareto analysis
    python main.py --model       # Export only the Power BI star schema
"""

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path

# ── Ensure src/ is on the path ──────────────────────────────────────────────
SRC_DIR = Path(__file__).parent / "src"
sys.path.insert(0, str(SRC_DIR))

# ── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
LOGS_DIR = BASE_DIR / "logs"

# Default dataset path — place CSV here after download from Kaggle
DEFAULT_DATASET_PATH = str(DATA_DIR / "SuperStoreOrders - SuperStoreOrders.csv")


# ─────────────────────────────────────────────────────────────────────────────
# Logging setup
# ─────────────────────────────────────────────────────────────────────────────
def setup_logging() -> logging.Logger:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = LOGS_DIR / f"pipeline_{timestamp}.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)-8s  %(name)-30s %(message)s",
        datefmt="%H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(str(log_file), encoding="utf-8"),
        ],
    )
    logger = logging.getLogger("pipeline")
    logger.info(f"Logging to: {log_file}")
    return logger


# ─────────────────────────────────────────────────────────────────────────────
# Pipeline steps
# ─────────────────────────────────────────────────────────────────────────────
def step_clean(dataset_path: str, logger: logging.Logger) -> dict:
    from data_loader import load_data
    from data_cleaning import clean_data

    logger.info("━" * 60)
    logger.info("STEP 1/6 — Data Loading & Cleaning")
    logger.info("━" * 60)
    t0 = time.time()

    df_raw = load_data(dataset_path)
    df_clean, quality_report = clean_data(
        df_raw, output_path=str(OUTPUT_DIR / "cleaned_superstore.csv")
    )

    elapsed = time.time() - t0
    logger.info(f"✓ Cleaning done in {elapsed:.1f}s — {len(df_clean):,} rows remain")
    return {"df_clean": df_clean, "quality_report": quality_report, "elapsed": elapsed}


def step_features(df_clean, logger: logging.Logger) -> dict:
    from feature_engineering import engineer_features

    logger.info("━" * 60)
    logger.info("STEP 2/6 — Monthly Sales Series")
    logger.info("━" * 60)
    t0 = time.time()

    outputs = engineer_features(df_clean, output_dir=str(OUTPUT_DIR))

    elapsed = time.time() - t0
    logger.info(f"✓ Monthly series done in {elapsed:.1f}s")
    return {"feature_outputs": outputs, "elapsed": elapsed}


def step_forecast(logger: logging.Logger) -> dict:
    from forecasting import run_forecast

    logger.info("━" * 60)
    logger.info("STEP 3/6 — Forecasting (model comparison + 3-month forecast)")
    logger.info("━" * 60)
    t0 = time.time()

    result = run_forecast(
        monthly_sales_path=str(OUTPUT_DIR / "monthly_sales.csv"),
        output_dir=str(OUTPUT_DIR),
    )

    elapsed = time.time() - t0
    logger.info(f"✓ Forecast done in {elapsed:.1f}s — best model: {result['best_model']} "
                f"(MAPE {result['best_mape_pct']}%)")
    return {**result, "elapsed": elapsed}


def step_anomaly(logger: logging.Logger) -> dict:
    from anomaly_detection import run_anomaly_detection

    logger.info("━" * 60)
    logger.info("STEP 4/6 — Anomaly Detection")
    logger.info("━" * 60)
    t0 = time.time()

    result = run_anomaly_detection(
        cleaned_path=str(OUTPUT_DIR / "cleaned_superstore.csv"),
        output_dir=str(OUTPUT_DIR),
    )

    elapsed = time.time() - t0
    logger.info(f"✓ Anomaly detection done in {elapsed:.1f}s  — {result['total_anomalies']} anomalies")
    return {**result, "elapsed": elapsed}


def step_pareto(logger: logging.Logger) -> dict:
    from pareto_analysis import run_pareto_analysis

    logger.info("━" * 60)
    logger.info("STEP 5/6 — Pareto Analysis & KPIs")
    logger.info("━" * 60)
    t0 = time.time()

    result = run_pareto_analysis(
        cleaned_path=str(OUTPUT_DIR / "cleaned_superstore.csv"),
        output_dir=str(OUTPUT_DIR),
    )

    elapsed = time.time() - t0
    logger.info(f"✓ Pareto done in {elapsed:.1f}s")
    return {**result, "elapsed": elapsed}


def step_model(df_clean, logger: logging.Logger) -> dict:
    from star_schema import export_star_schema

    logger.info("━" * 60)
    logger.info("STEP 6/6 — Star Schema Export for Power BI")
    logger.info("━" * 60)
    t0 = time.time()

    tables = export_star_schema(
        df_clean, output_dir=str(OUTPUT_DIR),
        forecast_path=str(OUTPUT_DIR / "monthly_forecast.csv"),
    )

    elapsed = time.time() - t0
    logger.info(f"✓ Star schema exported to output/model/ in {elapsed:.1f}s")
    return {"model_tables": {k: len(v) for k, v in tables.items()},
            "true_orders": int(tables["fact_sales"]["order_key"].nunique())}


# ─────────────────────────────────────────────────────────────────────────────
# Master report generator
# ─────────────────────────────────────────────────────────────────────────────
def generate_master_report(results: dict, total_elapsed: float) -> str:
    """Generate master_report.md from collected pipeline results."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "# ProfitPulse — Pipeline Master Report",
        f"\n**Generated:** {now}  ",
        f"**Total Runtime:** {total_elapsed:.1f} seconds\n",
        "---\n",
    ]

    # Quality Report
    if "quality_report" in results:
        qr = results["quality_report"]
        lines += [
            "## 1. Data Quality Report",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Raw Rows | {qr.get('raw_rows', 'N/A'):,} |",
            f"| Clean Rows | {qr.get('clean_rows', 'N/A'):,} |",
            f"| Rows Removed | {qr.get('rows_removed', 'N/A'):,} |",
            f"| Exact Duplicates Removed | {qr.get('duplicates_before', 0)} |",
            f"| Repeated Order Lines (kept) | {qr.get('repeated_order_lines_kept', 0)} |",
            "",
        ]
        if qr.get("outlier_report"):
            lines.append("### Outliers flagged (3 × IQR rule — rows kept, not removed)")
            for col, stats in qr["outlier_report"].items():
                lines.append(f"- **{col}**: {stats['outliers_flagged']:,} flagged outside [{stats['lower_bound']:,}, {stats['upper_bound']:,}] — {stats['share_of_total_pct']}% of total {col}")
            lines.append("")

    # Forecast
    if "comparison" in results:
        lines += [
            "## 2. Forecasting: model comparison",
            f"Rolling backtest: 3-month-ahead forecasts from {results['windows']} starting months. "
            f"Lower MAPE is better. Best model: **{results['best_model']}**.",
            "",
            "| Model | MAPE | RMSE |",
            "|---|---|---|",
        ]
        for _, r in results["comparison"].iterrows():
            lines.append(f"| {r['model']} | {r['MAPE_pct']}% | ${r['RMSE']:,.0f} |")
        lines.append("")

    # Anomalies
    if "total_anomalies" in results:
        lines += [
            "## 3. Anomaly Detection",
            f"Flagged **{results['total_anomalies']:,}** order lines "
            f"({results['pct_anomalous']:.2f}%). Each flag has a written reason in `output/anomalies.csv`.",
            "",
            "| Type | Lines |",
            "|---|---|",
        ]
        for kind, n in results.get("anomalies_by_type", {}).items():
            lines.append(f"| {kind} | {n:,} |")
        lines.append("")

    # KPI
    if "kpi" in results:
        lines += [
            "## 4. Key Performance Indicators",
            "Same definitions as the Power BI measures (see `src/definitions.py`).",
            "",
            "| KPI | Value |",
            "|-----|-------|",
        ]
        for name, value in results["kpi"].items():
            if "%" in name:
                text = f"{value:.1f}%"
            elif name in ("Total Orders", "Customers"):
                text = f"{value:,}"
            elif value < 0:
                text = f"(${-value:,.0f})"
            else:
                text = f"${value:,.2f}" if name == "AOV" else f"${value:,.0f}"
            lines.append(f"| {name} | {text} |")
        lines.append("")

    lines += [
        "## 5. Output Files",
        "| File | Description |",
        "|------|-------------|",
        "| `output/cleaned_superstore.csv` | Cleaned dataset |",
        "| `output/monthly_sales.csv` | Monthly sales, profit, orders, quantity |",
        "| `output/forecast_model_comparison.csv` | Backtest error for each forecast model |",
        "| `output/monthly_forecast.csv` | Monthly sales, backtest and 3-month forecast |",
        "| `output/forecast.png` | Forecast chart |",
        "| `output/anomalies.csv` | Every flagged order line, with its reason |",
        "| `output/anomaly_scatter.png` | Anomaly scatter chart |",
        "| `output/pareto_products.csv` | Products ranked by sales, with cumulative share |",
        "| `output/pareto_sub_categories.csv` | Sub-category Pareto table |",
        "| `output/pareto_sub_categories.png` | Sub-category Pareto chart |",
        "| `output/kpi_summary.csv` | Headline KPIs |",
        "| `output/model/*.csv` | Star-schema tables loaded by Power BI |",
        "",
        "---",
        "*ProfitPulse — Superstore Sales Analytics*",
    ]

    report = "\n".join(lines)
    report_path = BASE_DIR / "master_report.md"
    report_path.write_text(report, encoding="utf-8")
    return str(report_path)


# ─────────────────────────────────────────────────────────────────────────────
# Argument parsing + main entry
# ─────────────────────────────────────────────────────────────────────────────
def parse_args():
    parser = argparse.ArgumentParser(
        description="ProfitPulse — Superstore Sales Analytics Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --full                  # Run full pipeline
  python main.py --clean                 # Data cleaning only
  python main.py --forecast              # Forecasting only
  python main.py --anomaly               # Anomaly detection only
  python main.py --pareto                # Pareto analysis only
  python main.py --model                 # Power BI star schema only
  python main.py --full --data myfile.csv
        """,
    )
    parser.add_argument("--data", default=DEFAULT_DATASET_PATH,
                        help="Path to the raw Superstore CSV (default: data/SuperStoreOrders - SuperStoreOrders.csv)")
    parser.add_argument("--full", action="store_true", help="Run full pipeline")
    parser.add_argument("--clean", action="store_true", help="Run data cleaning step only")
    parser.add_argument("--forecast", action="store_true", help="Run forecasting only")
    parser.add_argument("--anomaly", action="store_true", help="Run anomaly detection only")
    parser.add_argument("--pareto", action="store_true", help="Run Pareto analysis only")
    parser.add_argument("--model", action="store_true", help="Export Power BI star schema only")
    return parser.parse_args()


def main():
    args = parse_args()
    logger = setup_logging()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    logger.info("╔" + "═" * 58 + "╗")
    logger.info("║  ProfitPulse — Superstore Sales Analytics               ║")
    logger.info("╚" + "═" * 58 + "╝")

    pipeline_start = time.time()
    results = {}
    validation_errors = []

    # ── Mode selection ───────────────────────────────────────────────────────
    run_full = args.full or not any([args.clean, args.forecast, args.anomaly, args.pareto, args.model])

    try:
        # Step 1 — Clean (required for almost everything)
        if run_full or args.clean:
            step_result = step_clean(args.data, logger)
            results.update(step_result)
            df_clean = step_result["df_clean"]

            # Validation
            assert len(df_clean) > 0, "Cleaned dataset is empty!"
            assert "profit_ratio" in df_clean.columns, "Missing profit_ratio column!"
            logger.info("✓ Validation passed: cleaned dataset OK")

        # Step 2 — Features
        if run_full:
            step_result = step_features(results.get("df_clean"), logger)
            results.update(step_result)

        # Step 3 — Forecast
        if run_full or args.forecast:
            monthly_path = OUTPUT_DIR / "monthly_sales.csv"
            if not monthly_path.exists():
                logger.error("monthly_sales.csv not found. Run --clean first to generate features.")
                sys.exit(1)
            step_result = step_forecast(logger)
            results.update(step_result)

        # Step 4 — Anomaly
        if run_full or args.anomaly:
            cleaned_path = OUTPUT_DIR / "cleaned_superstore.csv"
            if not cleaned_path.exists():
                logger.error("cleaned_superstore.csv not found. Run --clean first.")
                sys.exit(1)
            step_result = step_anomaly(logger)
            results.update(step_result)

        # Step 5 — Pareto
        if run_full or args.pareto:
            step_result = step_pareto(logger)
            results.update(step_result)

        # Step 6 — Star schema for Power BI (needs cleaned data + forecast)
        if run_full or args.model:
            df_clean = results.get("df_clean")
            if df_clean is None:
                # Running --model alone: reload the cleaned file from disk
                import pandas as pd
                df_clean = pd.read_csv(OUTPUT_DIR / "cleaned_superstore.csv",
                                       parse_dates=["order_date", "ship_date"])
            step_result = step_model(df_clean, logger)
            results.update(step_result)

    except FileNotFoundError as e:
        logger.error(f"File not found: {e}")
        logger.error("Please ensure the Superstore CSV is placed in the data/ folder.")
        logger.error("Download from: https://www.kaggle.com/datasets/thuandao/superstore-sales-analytics")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"Pipeline failed: {e}")
        sys.exit(1)

    # ── Master report ────────────────────────────────────────────────────────
    if run_full:
        total_elapsed = time.time() - pipeline_start
        report_path = generate_master_report(results, total_elapsed)
        logger.info(f"\n📄 Master report saved: {report_path}")

    total_time = time.time() - pipeline_start
    logger.info("")
    logger.info("╔" + "═" * 58 + "╗")
    logger.info(f"║  ✅ Pipeline completed in {total_time:.1f}s".ljust(60) + "║")
    logger.info("╚" + "═" * 58 + "╝")


if __name__ == "__main__":
    main()
