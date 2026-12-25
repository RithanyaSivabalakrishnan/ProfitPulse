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
-- Blank when there are no sales in the period (e.g. 2015, which only has
-- forecast). Otherwise it would show -100%, which looks like a collapse.
Sales YoY % =
IF (
    NOT ISBLANK ( [Total Sales] ),
    DIVIDE ( [Total Sales] - [Sales PY], [Sales PY] )
)
```
**Format:** Percentage, 1 decimal

```dax
Sales PM = CALCULATE ( [Total Sales], DATEADD ( 'Date'[Date], -1, MONTH ) )
```
**Format:** Currency, 0 decimals

```dax
Sales MoM % =
IF (
    NOT ISBLANK ( [Total Sales] ),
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

```dax
Forecast Sales = SUM ( fact_forecast[Forecast] )
```
**Format:** Currency, 0 decimals

```dax
Forecast Lower 95% = SUM ( fact_forecast[Lower_CI] )
```
**Format:** Currency, 0 decimals

```dax
Forecast Upper 95% = SUM ( fact_forecast[Upper_CI] )
```
**Format:** Currency, 0 decimals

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

Sales by year: 2011 = $2,259,511 · 2012 = $2,677,493 · 2013 = $3,405,860 · 2014 = $4,300,041.
**Sales YoY %** for 2014 should be **26.3%**.