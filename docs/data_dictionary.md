# ProfitPulse — Data Dictionary

The tables Power BI loads from `output/model/`, plus the `Date` table built in DAX.
"Grain" is what one row represents.

## fact_sales

**Grain:** one order line (one product within one order). 51,290 rows.

| Column | Type | Description |
|---|---|---|
| `line_id` | Whole number | Unique row number (surrogate key) |
| `order_key` | Whole number | Surrogate key for a real order: `order_id` + `order_date` + `customer_name`. Use this to count orders |
| `order_id` | Text | Order ID from the source. **Not unique**: reused for different customers and dates. Its prefix (`US-`, `CA-`, …) doesn't indicate the country |
| `order_date` | Date | Date the order was placed (active relationship to `Date`) |
| `ship_date` | Date | Date the order shipped (inactive relationship to `Date`) |
| `product_key` | Whole number | → `dim_product` |
| `customer_key` | Whole number | → `dim_customer` |
| `geo_key` | Whole number | → `dim_geography` |
| `ship_mode` | Text | Same Day, First Class, Second Class, Standard Class |
| `order_priority` | Text | Critical, High, Medium, Low |
| `sales` | Whole number | Sale value in US dollars, after discount. **Rounded to whole dollars in the source** |
| `quantity` | Whole number | Units sold |
| `discount` | Decimal | Discount as a fraction (0.2 = 20%). Range 0–0.85 |
| `profit` | Decimal | Profit in US dollars (negative = loss). Not rounded. 668 lines have exactly 0, possibly missing values |
| `shipping_cost` | Decimal | Shipping cost in US dollars |
| `days_to_ship` | Whole number | `ship_date` − `order_date`, 0–7 days |
| `discount_band` | Text | 0%, Up to 10%, 10-20%, 20-30%, 30-40%, 40-50%, Over 50%. Each band includes its upper edge |
| `discount_band_order` | Whole number | 1–7, sort order for `discount_band` |
| `is_outlier_sales` | True/False | Sales outside 3 × IQR. Flag only, rows are never removed |
| `is_outlier_profit` | True/False | Profit outside 3 × IQR. Flag only |
| `is_anomaly` | True/False | Flagged by anomaly detection (see `src/anomaly_detection.py`) |
| `anomaly_type` | Text | Data error, Unusual margin, Unusual shipping cost; blank if not flagged |
| `anomaly_reason` | Text | Written reason, e.g. "Margin −25% vs typical 34% for Binders at 20% discount" |
| `anomaly_score` | Decimal | Distance from similar lines in robust z units; above 3.5 is flagged; 0 if not flagged |

## dim_product

**Grain:** one product. 10,768 rows.

| Column | Type | Description |
|---|---|---|
| `product_key` | Whole number | Surrogate key |
| `product_id` | Text | Product ID from the source. **Not unique**: 457 IDs cover more than one product |
| `product_name` | Text | Product name |
| `category` | Text | Furniture, Office Supplies, Technology |
| `sub_category` | Text | 17 sub-categories (Phones, Chairs, Tables, …) |

## dim_customer

**Grain:** one customer. 795 rows.

| Column | Type | Description |
|---|---|---|
| `customer_key` | Whole number | Surrogate key |
| `customer_name` | Text | Customer name (the source has no customer ID) |
| `segment` | Text | Consumer, Corporate, Home Office |

## dim_geography

**Grain:** one location (country + state + region + market). 1,126 rows.

| Column | Type | Description |
|---|---|---|
| `geo_key` | Whole number | Surrogate key |
| `country` | Text | 147 countries (data category: Country/Region) |
| `state` | Text | State or province (data category: State or Province) |
| `region` | Text | Sales region |
| `market` | Text | APAC, EU, US, LATAM, EMEA, Africa, Canada. Austria and Mongolia appear in two markets in the source |

## fact_forecast

**Grain:** one month. Jan 2011 – Mar 2015.

| Column | Type | Description |
|---|---|---|
| `month_start` | Date | First day of the month (→ `Date`) |
| `Forecast` | Decimal | Past months: 1-month-ahead forecast made using only earlier data (from Jan 2013). Future months: the 3-month forecast |
| `Lower_CI`, `Upper_CI` | Decimal | 95% interval, from the model's backtest errors. Future months only |
| `Is_Forecast` | True/False | True for the 3 future months |

## Date (built in Power BI with DAX)

**Grain:** one day. 1 Jan 2011 – 31 Dec 2015. Marked as the model's date table.

| Column | Description |
|---|---|
| `Date` | The day |
| `Year`, `Quarter`, `Month`, `Month Number` | Calendar parts (`Month` sorted by `Month Number`) |
| `Year Month` | Text, e.g. "2014-03" |
| `Month Start` | First day of the month, for monthly charts and the forecast |

## Parameter tables (what-if)

`Max Discount` (0–0.85) and `Volume Kept` (0.5–1) are slider tables created with
**Modeling → New parameter**. They have no relationships; measures read them with `SELECTEDVALUE`.
