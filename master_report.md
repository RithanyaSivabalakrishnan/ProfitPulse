# ProfitPulse — Pipeline Master Report

**Generated:** 2026-12-19 21:09:19  
**Total Runtime:** 25.7 seconds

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

## 2. ARIMA Forecasting Results
| Metric | Value |
|--------|-------|
| AIC | 1116.14 |
| BIC | 1125.06 |
| Validation RMSE | $68,727.38 |
| RMSE % of mean | 13.9% |
| Ljung-Box p-value | 0.983 |
| White Noise Residuals | True |

## 3. Anomaly Detection Summary
| Metric | Value |
|--------|-------|
| Total Anomalies | 14313 |
| % of Orders | 27.91% |
| Avg Revenue Impact | $404.90 |

### Business Rule Violations
- **Negative Profit**: 12543
- **Impossible Ship Time**: 0
- **Zero/Negative Sales**: 1
- **High Discount (>80%)**: 2

## 4. Key Performance Indicators
| KPI | Value |
|-----|-------|
| Total Sales | $12,642,905.00 |
| Total Profit | $1,469,034.82 |
| Total Orders | 25,035 |
| AOV | $505.01 |
| Profit Margin | 11.62% |
| Win Rate | 74.92% |
| Avg CLV | $15,903.03 |

## 5. Output Files
| File | Description |
|------|-------------|
| `output/cleaned_superstore.csv` | Cleaned dataset |
| `output/monthly_sales.csv` | Monthly aggregated + lag features |
| `output/cohort_matrix.csv` | Customer cohort retention table |
| `output/category_metrics.csv` | Category profitability ranking |
| `output/kpi_summary.csv` | Aggregate KPI metrics |
| `output/monthly_sales_arima.csv` | Historical + ARIMA forecast |
| `output/arima_forecast.png` | Forecast Plotly chart |
| `output/anomalies.csv` | Top-50 flagged anomalies |
| `output/anomaly_scatter.png` | Anomaly scatter chart |
| `output/pareto_products.csv` | Pareto product ranking |
| `output/pareto_regions.csv` | Regional revenue breakdown |
| `output/kpi_metrics.csv` | Detailed KPI metrics |
| `output/pareto_waterfall.png` | Waterfall revenue chart |

---
*ProfitPulse — Superstore Sales Analytics Dashboard*