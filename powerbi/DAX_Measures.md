# ProfitPulse — DAX Measures

Every number on the report comes from one of these measures. Create them in the
`_Measures` table (see `Model_Guide.md`, step 6). Comments explain *why* each one
is written the way it is.

Ground rules used throughout:

- **Explicit measures only.** Never drag a raw column into a visual and let Power BI
  auto-sum it. A measure is defined once, named clearly, and reused everywhere.
- **`DIVIDE()` instead of `/`.** `DIVIDE(a, b)` returns blank when `b` is 0 or blank,
  instead of an error.
- **Percentages are ratios.** Write `DIVIDE(profit, sales)` (0.116), then set the
  measure's format to *Percentage*. Don't multiply by 100: `11.6` formatted as a
  percentage shows `1,160%`, and the measure can't be reused in other maths.
- **Every measure has a format.** Set it in **Measure tools → Format** right after creating
  the measure: pick *Currency* (choose **$ English (United States)**, since the data is in
  US dollars), *Percentage* or *Whole number*, then set the decimal places. Formatting the
  measure once means every visual shows it the same way.
- **Variable names start with `v`** in new measures (`vProducts`, `vHowMany`). DAX isn't
  case-sensitive and has many reserved words (`FIRSTDATE`, `TOPCOUNT`, `VALUES`…), so a
  plain name like `TopCount` can clash. Names may only use letters and digits (a double
  underscore `__` prefix is also allowed, a single `_` is not), so a `v` prefix is the
  simplest safe habit.
- **Measures build on measures.** `AOV` uses `[Total Sales]` and `[Total Orders]`, so
  if a definition changes, it changes everywhere.

---

## 1. Base measures

```dax
Total Sales = SUM ( fact_sales[sales] )
```
**Format:** Currency, 0 decimals

```dax
Total Profit = SUM ( fact_sales[profit] )
```
**Format:** Currency, 0 decimals

```dax
Total Quantity = SUM ( fact_sales[quantity] )
```
**Format:** Whole number, thousands separator on

```dax
-- order_key, not order_id: order_id is reused across different customers
-- and dates in this dataset, so counting it undercounts orders.
Total Orders = DISTINCTCOUNT ( fact_sales[order_key] )
```
**Format:** Whole number, thousands separator on

```dax
Customers = DISTINCTCOUNT ( fact_sales[customer_key] )
```
**Format:** Whole number, thousands separator on

## 2. Ratios

```dax
-- Average Order Value: revenue per order.
AOV = DIVIDE ( [Total Sales], [Total Orders] )
```
**Format:** Currency, 2 decimals

```dax
Profit Margin % = DIVIDE ( [Total Profit], [Total Sales] )
```
**Format:** Percentage, 1 decimal

```dax
-- Share of ORDERS that made money overall.
-- An order can have one profitable line and one loss-making line, so we must
-- add up profit per order first, then check whether that total is above zero.
-- (The old "Win Rate" counted any order with at least one profitable line.)
Profitable Orders % =
VAR OrderProfit =
    ADDCOLUMNS ( VALUES ( fact_sales[order_key] ), "@Profit", [Total Profit] )
RETURN
    DIVIDE (
        COUNTROWS ( FILTER ( OrderProfit, [@Profit] > 0 ) ),
        COUNTROWS ( OrderProfit )
    )
```
**Format:** Percentage, 1 decimal

```dax
-- Share of order LINES that lost money.
Loss-Making Lines % =
DIVIDE (
    CALCULATE ( COUNTROWS ( fact_sales ), fact_sales[profit] < 0 ),
    COUNTROWS ( fact_sales )
)
```
**Format:** Percentage, 1 decimal

```dax
-- Average discount per order line.
Avg Discount = AVERAGE ( fact_sales[discount] )
```
**Format:** Percentage, 1 decimal

```dax
-- Renamed from "CLV". True customer lifetime value needs margin, retention and
-- a time horizon. This is simply revenue per customer, so we call it that.
Sales per Customer = DIVIDE ( [Total Sales], [Customers] )
```
**Format:** Currency, 0 decimals

```dax
Avg Days to Ship = AVERAGE ( fact_sales[days_to_ship] )
```
**Format:** Decimal number, 1 decimal

```dax
Total Shipping Cost = SUM ( fact_sales[shipping_cost] )
```
**Format:** Currency, 0 decimals

```dax
-- Shipping cost as a share of sales.
Shipping Cost % of Sales = DIVIDE ( [Total Shipping Cost], [Total Sales] )
```
**Format:** Percentage, 1 decimal

## 3. Time intelligence

These only work because there is a proper `Date` table marked as the date table.

```dax
-- Same period, one year earlier. Whatever dates are in the filter
-- (a month, a quarter, a year), this shifts them back 12 months.
Sales PY = CALCULATE ( [Total Sales], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )
```
**Format:** Currency, 0 decimals

```dax
-- Only shown when exactly one year is in context (a Year slicer, or a year /
-- month row in a table or chart). Across several years "same period last year"
-- covers almost the same data, so the result (about 0%) means nothing.
-- Blank when the period has no sales (e.g. 2015, which only has forecast);
-- otherwise it would show -100%, which looks like a collapse.
Sales YoY % =
IF (
    HASONEVALUE ( 'Date'[Year] ) && NOT ISBLANK ( [Total Sales] ),
    DIVIDE ( [Total Sales] - [Sales PY], [Sales PY] )
)
```
**Format:** Percentage, 1 decimal

```dax
Sales PM = CALCULATE ( [Total Sales], DATEADD ( 'Date'[Date], -1, MONTH ) )
```
**Format:** Currency, 0 decimals

```dax
-- Same idea as YoY: only meaningful for a single month.
Sales MoM % =
IF (
    HASONEVALUE ( 'Date'[Year Month] ) && NOT ISBLANK ( [Total Sales] ),
    DIVIDE ( [Total Sales] - [Sales PM], [Sales PM] )
)
```
**Format:** Percentage, 1 decimal

```dax
Sales YTD = TOTALYTD ( [Total Sales], 'Date'[Date] )
```
**Format:** Currency, 0 decimals

```dax
-- Uses the INACTIVE relationship Date -> ship_date for this one measure,
-- so you can analyse sales by the date they shipped instead of ordered.
Sales by Ship Date =
CALCULATE (
    [Total Sales],
    USERELATIONSHIP ( 'Date'[Date], fact_sales[ship_date] )
)
```
**Format:** Currency, 0 decimals

## 4. Forecast

The forecast was made for **total company sales**. If someone filters to one
category or market, actual sales drop but the forecast wouldn't, so the two lines
would no longer be comparable. These measures therefore go blank whenever a
product, geography or customer filter is active.

```dax
Forecast Sales =
IF (
    NOT ISFILTERED ( dim_product )
        && NOT ISFILTERED ( dim_geography )
        && NOT ISFILTERED ( dim_customer ),
    SUM ( fact_forecast[Forecast] )
)
```
**Format:** Currency, 0 decimals

```dax
Forecast Lower 95% =
IF (
    NOT ISFILTERED ( dim_product )
        && NOT ISFILTERED ( dim_geography )
        && NOT ISFILTERED ( dim_customer ),
    SUM ( fact_forecast[Lower_CI] )
)
```
**Format:** Currency, 0 decimals

```dax
Forecast Upper 95% =
IF (
    NOT ISFILTERED ( dim_product )
        && NOT ISFILTERED ( dim_geography )
        && NOT ISFILTERED ( dim_customer ),
    SUM ( fact_forecast[Upper_CI] )
)
```
**Format:** Currency, 0 decimals

## 5. Pareto (Stage 3)

```dax
-- Running share of sales, from the biggest sub-category down.
-- For each sub-category on the axis: add up the sales of every sub-category
-- that sells at least as much as this one, divided by all sales.
-- ALLSELECTED keeps slicer filters (e.g. Market) but ignores the axis itself.
-- Use it only on a visual with dim_product[sub_category] on the axis.
Cumulative Sales % =
VAR CurrentSales = [Total Sales]
VAR SubCats =
    ADDCOLUMNS ( ALLSELECTED ( dim_product[sub_category] ), "@Sales", [Total Sales] )
RETURN
    DIVIDE (
        SUMX ( FILTER ( SubCats, [@Sales] >= CurrentSales ), [@Sales] ),
        SUMX ( SubCats, [@Sales] )
    )
```
**Format:** Percentage, 1 decimal

```dax
-- The 80/20 check: what share of sales comes from the top 20% of products?
-- Steps: list products with sales, take the top 20% by sales, divide their
-- sales by the total. Responds to slicers (try it per market).
Top 20% Products Sales Share =
VAR vProducts =
    FILTER (
        ADDCOLUMNS ( VALUES ( dim_product[product_key] ), "@Sales", [Total Sales] ),
        [@Sales] > 0
    )
VAR vHowMany = ROUNDUP ( COUNTROWS ( vProducts ) * 0.2, 0 )
VAR vTopProducts = TOPN ( vHowMany, vProducts, [@Sales], DESC )
RETURN
    DIVIDE ( SUMX ( vTopProducts, [@Sales] ), SUMX ( vProducts, [@Sales] ) )
```
**Format:** Percentage, 1 decimal

## 6. Discounts and what-if (Stage 4)

"Deep discount" means **more than 20%**: the point where, in this data, order lines
start losing money on average.

```dax
-- Total profit from order lines discounted more than 20%. (Negative: it's a loss.)
Profit on Deep Discounts =
CALCULATE ( [Total Profit], fact_sales[discount] > 0.2 )
```
**Format:** Currency, 0 decimals

```dax
-- Share of order lines discounted more than 20%.
Deep Discount Lines % =
DIVIDE (
    CALCULATE ( COUNTROWS ( fact_sales ), fact_sales[discount] > 0.2 ),
    COUNTROWS ( fact_sales )
)
```
**Format:** Percentage, 1 decimal

```dax
Profit Without Deep Discounts =
CALCULATE ( [Total Profit], fact_sales[discount] <= 0.2 )
```
**Format:** Currency, 0 decimals

### What-if: "what if we capped discounts?"

These use the two parameters created in `Insights_Guide.md`, step 3. Power BI creates
the measures `[Max Discount Value]` and `[Volume Kept Value]` for you.

How the simulation works, for every order line discounted more than the cap:

1. **List price** = sales ÷ (1 − discount). A $60 sale at 40% off had a list price of $100.
2. **Cost** = sales − profit. That doesn't change with the discount.
3. **New sales** = list price × (1 − cap). At a 20% cap, that $100 item sells for $80.
4. Some customers won't buy at the higher price, so new sales and cost are both multiplied
   by **Volume Kept** (e.g. 80% = one in five of those order lines is lost).
5. Lines at or below the cap don't change.

```dax
Simulated Sales =
VAR vCap = ROUND ( [Max Discount Value], 2 )
VAR vKeep = ROUND ( [Volume Kept Value], 2 )
RETURN
    SUMX (
        fact_sales,
        IF (
            fact_sales[discount] <= vCap,
            fact_sales[sales],
            vKeep * fact_sales[sales] / ( 1 - fact_sales[discount] ) * ( 1 - vCap )
        )
    )
```
**Format:** Currency, 0 decimals

```dax
Simulated Profit =
VAR vCap = ROUND ( [Max Discount Value], 2 )
VAR vKeep = ROUND ( [Volume Kept Value], 2 )
RETURN
    SUMX (
        fact_sales,
        IF (
            fact_sales[discount] <= vCap,
            fact_sales[profit],
            VAR vListPrice = fact_sales[sales] / ( 1 - fact_sales[discount] )
            VAR vCost = fact_sales[sales] - fact_sales[profit]
            RETURN
                vKeep * ( vListPrice * ( 1 - vCap ) - vCost )
        )
    )
```
**Format:** Currency, 0 decimals

*Why `ROUND(…, 2)`:* the parameter's values are generated in steps of 0.05, and
computers store numbers like 0.2 as 0.20000000001 or 0.19999999999. Rounding makes
sure a 20% discount is compared with exactly 0.20.

*Why `SUMX`:* the simulation has to be worked out **line by line** (each line has its own
discount and cost), then added up. `SUMX` goes through the table one row at a time,
calculates the expression for that row, and sums the results.

```dax
Profit Change = [Simulated Profit] - [Total Profit]
```
**Format:** Currency, 0 decimals

```dax
Simulated Margin % = DIVIDE ( [Simulated Profit], [Simulated Sales] )
```
**Format:** Percentage, 1 decimal

## 7. Anomalies (Stage 6)

```dax
-- Order lines flagged as anomalies (data errors, unusual margin, unusual shipping cost).
Anomaly Lines =
CALCULATE ( COUNTROWS ( fact_sales ), fact_sales[is_anomaly] = TRUE () )
```
**Format:** Whole number, thousands separator on

```dax
Anomaly Lines % = DIVIDE ( [Anomaly Lines], COUNTROWS ( fact_sales ) )
```
**Format:** Percentage, 1 decimal

```dax
Anomaly Sales =
CALCULATE ( [Total Sales], fact_sales[is_anomaly] = TRUE () )
```
**Format:** Currency, 0 decimals

```dax
-- Share of sales on flagged lines: shows whether anomalies could change the headline numbers.
Anomaly Sales % = DIVIDE ( [Anomaly Sales], [Total Sales] )
```
**Format:** Percentage, 1 decimal

---

## Check your numbers

With no filters applied and the formats above, your measures should show:

| Measure | Expected |
|---|---|
| Total Sales | $12,642,905 |
| Total Profit | $1,469,035 |
| Total Orders | 25,754 |
| Total Quantity | 178,312 |
| Customers | 795 |
| AOV | $490.91 |
| Profit Margin % | 11.6% |
| Profitable Orders % | 74.9% |
| Loss-Making Lines % | 24.5% |
| Sales per Customer | $15,903 |
| Avg Days to Ship | 4.0 |
| Total Shipping Cost | $1,352,821 |
| Shipping Cost % of Sales | 10.7% |
| Top 20% Products Sales Share | 69.7% |
| Profit on Deep Discounts | ($814,682) |
| Deep Discount Lines % | 22.1% |
| Profit Without Deep Discounts | $2,283,717 |
| Anomaly Lines | 549 |
| Anomaly Lines % | 1.1% |
| Anomaly Sales | $64,844 |
| Anomaly Sales % | 0.5% |

Sales by year: 2011 = $2,259,511 · 2012 = $2,677,493 · 2013 = $3,405,860 · 2014 = $4,300,041.
**Sales YoY %** for 2014 should be **26.3%**. With no year selected it shows blank (that's intended).

In a table with `dim_product[sub_category]` and `Cumulative Sales %`: Phones = 13.5%, Copiers = 25.4%, Tables = 78.0%, Labels = 100.0%.

What-if checks (Insights page sliders):

| Max Discount | Volume Kept | Simulated Profit | Profit Change | Simulated Margin % |
|---|---|---|---|---|
| 85% (no cap) | any | $1,469,035 | $0 | 11.6% |
| 20% | 100% | $2,501,538 | $1,032,503 | 18.3% |
| 20% | 80% | $2,457,974 | $988,939 | 18.8% |
| 20% | 50% | $2,392,627 | $923,593 | 19.6% |
| 30% | 80% | $2,166,695 | $697,660 | 16.8% |
