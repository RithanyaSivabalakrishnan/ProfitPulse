# ProfitPulse: Where Is Superstore Losing Profit?

An end-to-end sales and profitability analysis of a global retailer: a Python pipeline that
cleans and validates **51,290 order lines** ($12.6M in sales, 147 countries, 2011–2014), a
star-schema Power BI model, and a seven-page report that ends in a costed recommendation.

![Insights page](docs/screenshots/06_insights.png)

---

## Key findings

1. **Discounts above 20% cost $815K, equal to 55% of total profit.**
   22% of order lines are discounted above 20%, and every discount band above 20% loses money
   on average. Margin falls from **+25.3%** on undiscounted lines to **−111%** on lines
   discounted over 50%.
2. **EMEA's margin (5.4%) is under half the company average (11.6%), and it discounts the most.**
   EMEA has the highest average discount (19.6%). Canada, which gives no discounts, earns 26.6%.
3. **Tables is the only sub-category that loses money (−$64K), and all of its losses come from deep discounts.**
   54% of Tables lines are discounted above 20%. Those lose $133K; the rest earn $68K.
4. **Sales are concentrated, but less than the 80/20 rule suggests.**
   The top 20% of products bring in **69.7%** of sales. Sales grew **26.3%** in 2014.

### Recommendation

**Cap discounts at 20%, starting with Tables and the EMEA market.** A what-if simulation in the
report estimates **+$989K profit** (margin 11.6% → 18.8%), even if one in five deeply discounted
order lines is lost. Test it in one market first and compare against the rest before rolling it out.

### Limitations

- The analysis shows that deep discounts and losses go together. It doesn't prove discounts
  *cause* the losses: some products may be discounted because they weren't selling.
- The simulation assumes cost per line stays fixed and uses one "volume kept" rate for every product.
- Sales are rounded to whole dollars in the source data; profit isn't.
- All 795 customers were first seen in 2011, so acquisition and retention can't be analysed.

---

## The report

| Page | Question it answers |
|---|---|
| **Overview** | How is the business doing, and where is it heading? |
| **Products** | Which products drive sales, and which ones lose money? |
| **Markets** | Where do we sell, and where are margins weak? |
| **Customers** | Who buys, and are any customers unprofitable? |
| **Discounts** | How much do deep discounts cost us, and what if we capped them? |
| **Anomalies** | Which order lines look wrong, and why? |
| **Insights** | What did we find, and what should the business do? |

| | |
|---|---|
| ![Overview](docs/screenshots/01_overview.png) | ![Products](docs/screenshots/02_products.png) |
| ![Markets](docs/screenshots/03_markets.png) | ![Customers](docs/screenshots/04_customers.png) |

**The Discounts page** includes a what-if simulator: two sliders set a maximum discount and the
share of affected sales that would be kept at the higher price, and the report recalculates
profit line by line.

![Discounts page](docs/screenshots/05_discounts.png)

---

## Forecasting: testing models instead of assuming one

Six models were compared with a **rolling backtest**: from each of 22 starting months, forecast
the next 3 months using only earlier data, then compare with what actually happened.

| Model | MAPE |
|---|---|
| **Seasonal naive + growth** (same month last year × yearly growth) | **11.4%** (chosen) |
| ETS (Holt-Winters) | 12.1% |
| SARIMA(0,1,1)(0,1,1,12) | 13.5% |
| Seasonal naive (same month last year) | 20.0% |
| ARIMA(2,1,2), the original model | 27.3% |
| Naive (repeat last month) | 29.2% |

The original non-seasonal ARIMA was barely better than repeating last month. With four years of
strongly seasonal data, the simplest seasonal method tested best, so that's what the report uses.
The 95% interval comes from the chosen model's own backtest errors. The pipeline re-runs this
comparison every time, so the choice updates if new data favours a different model.

## Anomalies: unusual compared with what?

An order line is flagged when its **margin** is far from lines of the same sub-category at the same
discount, when its **shipping cost** is far from lines with the same ship mode and priority, or when it
holds an **impossible value**. "Far" uses a robust z-score (median and MAD) with the standard 3.5 cut-off.
Each flag has a written reason, e.g. *"Margin −25% vs typical 34% for Binders at 20% discount."*

- **549 lines (1.1%) flagged**, down from 27.9% in the first version, which treated every loss-making
  line as an anomaly. Losses are a pattern here (the discount story), not an exception.
- **LATAM has 20% of order lines but 47% of the anomalies**, so its pricing and cost data is the
  first place to check.
- Flagged lines are only 0.5% of sales, so the headline findings don't depend on them.

![Anomalies page](docs/screenshots/07_anomalies.png)

---

## Data quality: what was wrong and how it was fixed

The first version of this pipeline kept only **11,365 of 51,290 rows** and reported **$1.28M**
in sales instead of **$12.64M**. Three bugs caused it:

| Problem | Effect | Fix |
|---|---|---|
| Dates are day/month/year but were parsed as month/day/year | 31,223 rows dropped; shipping times of 100+ days | Explicit `%d/%m/%Y` format; pipeline stops if any date fails to parse |
| 2,630 sales values contain a thousands separator (`"1,648"`) | Read as text, turned into blanks, then filled with the median | `read_csv(thousands=",")`; non-numeric values now raise an error instead of being silently coerced |
| Outliers (3×IQR) were deleted | Removed rows holding 41% of sales and 52% of profit, including the biggest losses | Outliers are **flagged** (`is_outlier_*` columns), never deleted |

Building the data model found two more issues in the source data:

- **Order IDs are reused** across different customers and dates. Counting distinct `order_id`
  gives 25,035 orders; the real number (order ID + date + customer) is **25,754**.
- **Product IDs are reused** for different products (457 IDs cover more than one product name).
- **The order ID prefix doesn't match the country**: `US-` orders are mostly in LATAM countries and
  most US-market orders start with `CA-`, so geography always comes from the country column.
- **668 order lines have profit of exactly $0**, 579 of them undiscounted: probably missing values
  recorded as zero. They're documented, not changed.

Reused IDs are handled with **surrogate keys** in the star schema, and the definitions of an
order and a product live in one place (`src/definitions.py`), so the pipeline report and the
dashboard always agree. Every run ends with **reconciliation checks**: no rows lost, total
sales unchanged, shipping times plausible. Every column is described in the
[data dictionary](docs/data_dictionary.md).

---

## How it works

```mermaid
flowchart LR
    A[Raw CSV<br/>51,290 order lines] --> B[Load & validate]
    B --> C[Clean & flag outliers]
    C --> D[Forecast<br/>6-model backtest]
    C --> H[Anomaly flags<br/>peer comparison]
    C --> E[Star schema export]
    D --> E
    H --> E
    E --> F[Power BI model<br/>+ DAX measures]
    F --> G[7-page report]
```

### Data model

```mermaid
erDiagram
    dim_product ||--o{ fact_sales : product_key
    dim_customer ||--o{ fact_sales : customer_key
    dim_geography ||--o{ fact_sales : geo_key
    Date ||--o{ fact_sales : "order_date (active), ship_date (inactive)"
    Date ||--o{ fact_forecast : month_start
```

- **fact_sales**: one row per order line (sales, profit, discount, discount band, outlier and anomaly flags)
- **dim_product / dim_customer / dim_geography**: descriptive attributes, surrogate keys
- **Date**: a DAX calendar table, marked as the model's date table
- **fact_forecast**: monthly forecast with 95% interval

All report numbers come from **30+ explicit DAX measures** (no implicit auto-sums), including
time intelligence (YoY, MoM, YTD), a dynamic Pareto analysis, and the what-if simulation.
They're documented with explanations in [`powerbi/DAX_Measures.md`](powerbi/DAX_Measures.md).

---

## Run it yourself

```bash
pip install -r requirements.txt
python main.py --full
```

This writes the cleaned data, forecast and star-schema tables to `output/`, and a run summary to
[`master_report.md`](master_report.md) (KPIs use the same definitions as the dashboard). Individual steps: `--clean`, `--forecast`, `--anomaly`, `--pareto`, `--model`.

Run the tests (24 checks, one for each data-quality fix and analysis rule):

```bash
python -m pytest
```

Then open `Sales_Dashboard.pbix` in Power BI Desktop. If you moved the folder, update the file
paths in **Transform data → Data source settings**. To rebuild the model from scratch, follow
[`powerbi/Model_Guide.md`](powerbi/Model_Guide.md), [`powerbi/Dashboard_Guide.md`](powerbi/Dashboard_Guide.md),
[`powerbi/Insights_Guide.md`](powerbi/Insights_Guide.md) and
[`powerbi/Forecast_Anomaly_Guide.md`](powerbi/Forecast_Anomaly_Guide.md).

**Dataset:** Global Superstore orders, placed in `data/` as `SuperStoreOrders - SuperStoreOrders.csv`.
Source: [Kaggle](https://www.kaggle.com/datasets/thuandao/superstore-sales-analytics).

---

## Project structure

```
ProfitPulse/
├── main.py                    # Pipeline runner (CLI)
├── master_report.md           # Generated run summary
├── Sales_Dashboard.pbix       # Power BI report
├── src/
│   ├── data_loader.py         # Load CSV, check numeric types
│   ├── data_cleaning.py       # Parse dates, flag outliers, reconcile
│   ├── definitions.py         # Shared definitions: order, product, KPIs
│   ├── feature_engineering.py # Monthly sales series
│   ├── forecasting.py         # Model comparison (backtest) + 3-month forecast
│   ├── anomaly_detection.py   # Peer-comparison anomaly flags with reasons
│   ├── pareto_analysis.py     # Pareto analysis and KPI summary
│   └── star_schema.py         # Fact and dimension tables for Power BI
├── powerbi/
│   ├── DAX_Measures.md        # Every measure, with explanations
│   ├── Model_Guide.md         # Building the data model
│   ├── Dashboard_Guide.md     # Building pages 1–4
│   ├── Insights_Guide.md      # Discounts page, what-if and insights
│   └── Forecast_Anomaly_Guide.md  # Forecast update and Anomalies page
├── tests/                     # pytest checks for cleaning, model, anomalies, forecast
├── data/                      # Source CSV (download from Kaggle)
├── output/                    # Generated by the pipeline (not in git)
│   └── model/                 # Star-schema tables loaded by Power BI
└── docs/
    ├── data_dictionary.md     # Every table and column
    └── screenshots/           # Report screenshots used in this README
```

---

## Possible extensions

- Flag the 668 zero-profit lines as possible missing values, and check them against the source system.
- Investigate LATAM's pricing data, where anomalies are concentrated.
- Test the 20% discount cap as an experiment in one market, then compare actual results with the simulation.

---

## Tech stack

| Layer | Tools |
|---|---|
| Data processing | Python, pandas, NumPy |
| Forecasting | statsmodels (SARIMA, ETS), rolling-origin backtesting |
| Anomaly detection | Robust (median/MAD) z-scores within peer groups |
| Charts (pipeline) | Plotly |
| BI | Power BI Desktop, Power Query, DAX |
| Testing | pytest |
