# ProfitPulse — Pipeline Master Report

**Generated:** 2026-12-26 14:13:32  
**Total Runtime:** 104.3 seconds

---

## 1. Data Quality Report
| Metric | Value |
|--------|-------|
| Raw Rows | 51,290 |
| Clean Rows | 51,290 |
| Rows Removed | 0 |
| Exact Duplicates Removed | 0 |
| Repeated Order Lines (kept) | 38 |

### Outliers flagged (3 × IQR rule — rows kept, not removed)
- **sales**: 3,015 flagged outside [-629.0, 911.0] — 40.9% of total sales
- **profit**: 5,920 flagged outside [-110.43, 147.24] — 52.0% of total profit

## 2. Forecasting: model comparison
Rolling backtest: 3-month-ahead forecasts from 22 starting months. Lower MAPE is better. Best model: **Seasonal naive + growth**.

| Model | MAPE | RMSE |
|---|---|---|
| Seasonal naive + growth | 11.4% | $46,514 |
| ETS (Holt-Winters) | 12.1% | $47,177 |
| SARIMA(0,1,1)(0,1,1,12) | 13.5% | $52,937 |
| Seasonal naive (same month last year) | 20.0% | $78,072 |
| ARIMA(2,1,2) | 27.3% | $94,515 |
| Naive (last month) | 29.2% | $105,718 |

## 3. Anomaly Detection
Flagged **549** order lines (1.07%). Each flag has a written reason in `output/anomalies.csv`.

| Type | Lines |
|---|---|
| Unusual margin | 529 |
| Unusual shipping cost | 19 |
| Data error | 1 |

## 4. Key Performance Indicators
Same definitions as the Power BI measures (see `src/definitions.py`).

| KPI | Value |
|-----|-------|
| Total Sales | $12,642,905 |
| Total Profit | $1,469,035 |
| Total Orders | 25,754 |
| Customers | 795 |
| AOV | $490.91 |
| Profit Margin % | 11.6% |
| Profitable Orders % | 74.9% |
| Loss-Making Lines % | 24.5% |
| Sales per Customer | $15,903 |
| Profit on Deep Discounts | ($814,682) |
| Deep Discount Lines % | 22.1% |
| Top 20% Products Sales Share % | 69.7% |

## 5. Output Files
| File | Description |
|------|-------------|
| `output/cleaned_superstore.csv` | Cleaned dataset |
| `output/monthly_sales.csv` | Monthly sales, profit, orders, quantity |
| `output/forecast_model_comparison.csv` | Backtest error for each forecast model |
| `output/monthly_forecast.csv` | Monthly sales, backtest and 3-month forecast |
| `output/forecast.png` | Forecast chart |
| `output/anomalies.csv` | Every flagged order line, with its reason |
| `output/anomaly_scatter.png` | Anomaly scatter chart |
| `output/pareto_products.csv` | Products ranked by sales, with cumulative share |
| `output/pareto_sub_categories.csv` | Sub-category Pareto table |
| `output/pareto_sub_categories.png` | Sub-category Pareto chart |
| `output/kpi_summary.csv` | Headline KPIs |
| `output/model/*.csv` | Star-schema tables loaded by Power BI |

---
*ProfitPulse — Superstore Sales Analytics*