# ProfitPulse — Power BI Model Guide (Stage 2)

This builds the data model: tables, a Date table, relationships and measures.
Report pages come in Stage 3. Follow the steps in order; each one says *why*.

Before you start, run `python main.py --full`. It creates `output/model/` with five CSVs.

---

## Step 0 — Start a fresh file

Rename your current `Sales_Dashboard.pbix` to `Sales_Dashboard_old.pbix` and open a
**new blank report**.

*Why:* every visual in the old file points at old tables and columns that no longer
exist (`kpi_metrics`, `category_metrics`, …). Patching them is slower than rebuilding.
Keep the old file open in a second window if you want to copy layout ideas.

## Step 1 — Turn off Auto date/time

**File → Options and settings → Options → Current File → Data Load →** untick
**Auto date/time**.

*Why:* by default Power BI builds a hidden date table for *every* date column. That's
what put "Year / Quarter / Month / Day" hierarchies on your old cohort matrix. It bloats
the file and breaks time-intelligence. We'll build one proper Date table instead.

## Step 2 — Load the five tables

**Home → Get Data → Text/CSV**, and load each file from `output/model/`:

| Table | Grain (what one row is) |
|---|---|
| `fact_sales` | one order line |
| `dim_product` | one product |
| `dim_customer` | one customer |
| `dim_geography` | one location (country + state + region + market) |
| `fact_forecast` | one month |

For each file, click **Transform Data** instead of **Load**, and check the column types in
Power Query (the icon left of each column name):

- `order_date`, `ship_date`, `month_start` → **Date** (not Date/Time)
- every `*_key` and `line_id` → **Whole Number**
- `sales`, `quantity` → **Whole Number** (this dataset stores sales rounded to whole
  dollars, so Power BI detects them as whole numbers; that's correct here)
- `profit`, `discount`, `shipping_cost`, `Forecast`, `Lower_CI`, `Upper_CI` → **Decimal Number**

> If you ever load data where sales has cents, change `sales` to **Decimal Number**.
> A Whole Number column silently rounds away the cents.
- `is_outlier_*`, `Is_Forecast` → **True/False**

Then **Close & Apply**.

*Why:* wrong types fail silently. A key stored as text won't relate to a number, and
a date stored as text can't use the Date table.

*The idea — grain:* before using any table, be able to say what one row means.
Most modelling mistakes (double counting, wrong totals) come from mixing grains.

## Step 3 — Create the Date table

**Modeling → New Table**, paste:

```dax
Date =
VAR StartDay = DATE ( YEAR ( MIN ( fact_sales[order_date] ) ), 1, 1 )
VAR EndDay   = DATE ( YEAR ( MAX ( fact_forecast[month_start] ) ), 12, 31 )
RETURN
    ADDCOLUMNS (
        CALENDAR ( StartDay, EndDay ),
        "Year", YEAR ( [Date] ),
        "Quarter", "Q" & QUARTER ( [Date] ),
        "Month Number", MONTH ( [Date] ),
        "Month", FORMAT ( [Date], "MMM" ),
        "Year Month", FORMAT ( [Date], "YYYY-MM" ),
        "Month Start", DATE ( YEAR ( [Date] ), MONTH ( [Date] ), 1 )
    )
```

> **Naming tip:** DAX isn't case-sensitive, so a variable called `FirstDate` clashes with
> the built-in `FIRSTDATE()` function and gives *"The syntax for 'FirstDate' is incorrect"*.
> Avoid variable names that match DAX functions (`FirstDate`, `LastDate`, `Date`, `Year`, `Values`…).

Then:

1. Select the `Date` table → **Table tools → Mark as date table** → choose `Date[Date]`.
2. Select the `Month` column → **Column tools → Sort by column → Month Number**
   (otherwise months sort alphabetically: Apr, Aug, Dec…).
3. Select the `Year` column → **Column tools → Summarization → Don't summarize**. Do the same
   for `Month Number`. Otherwise Power BI treats them as numbers to add up: putting `Year` in a
   table gives one row with "Sum of Year" instead of one row per year.

*Why a Date table:* time-intelligence functions (`SAMEPERIODLASTYEAR`, `TOTALYTD`,
`DATEADD`) need a table with **every** day, with no gaps, covering full years. A fact
table's date column has gaps (days with no orders), so the old YoY measure couldn't work.
The table runs to the end of 2015 so the forecast months are covered too.

## Step 4 — Create the relationships

Open **Model view** (left sidebar). Drag from the dimension's key to the fact's key:

| From (one side) | To (many side) | Active? |
|---|---|---|
| `dim_product[product_key]` | `fact_sales[product_key]` | ✅ |
| `dim_customer[customer_key]` | `fact_sales[customer_key]` | ✅ |
| `dim_geography[geo_key]` | `fact_sales[geo_key]` | ✅ |
| `Date[Date]` | `fact_sales[order_date]` | ✅ |
| `Date[Date]` | `fact_sales[ship_date]` | ❌ inactive (dashed line) |
| `Date[Date]` | `fact_forecast[month_start]` | ✅ |

Double-click each relationship to check it says **Many to one (\*:1)** and cross-filter
direction **Single**. Power BI may show the same relationship the other way round
(`fact_sales` first, the dimension second): that's identical, as long as it says Many to one.

Power BI usually auto-detects the three `*_key` relationships (same column names on both
sides) but **not** the three `Date` ones, because the column names differ. Create those yourself:
in Model view, drag `Date[Date]` onto `fact_sales[order_date]`, then onto `fact_sales[ship_date]`,
then onto `fact_forecast[month_start]`. Power BI makes the ship-date one inactive automatically,
because `Date` already has an active path to `fact_sales`. Delete any relationship that isn't
in the table above.

*Why this shape:* this is the **star schema** — one fact table of events in the middle,
dimension tables of descriptions around it, filters flowing one way: from dimension to fact.
When a slicer picks "Technology", it filters `dim_product`, which filters `fact_sales`,
which every measure reads. That's why slicers will now work on every visual. In the old
file, slicers on `cleaned_superstore` couldn't reach separate summary tables like
`kpi_metrics`, so many cards ignored them.

*Why one inactive relationship:* a table can have only one active path to `Date`. Order date
is the main one; ship date is kept inactive and switched on inside a single measure with
`USERELATIONSHIP` (see `Sales by Ship Date` in `DAX_Measures.md`).

*Why the forecast joins at `month_start`:* `fact_forecast` is monthly, so it joins on the
first day of each month. Always show it by `Date[Year Month]` or `Date[Month Start]`, never by day.

## Step 5 — Hide what report users shouldn't drag

In Model view, right-click a column → **Hide in report view**. Hide exactly these:

| Table | Hide | Keep visible |
|---|---|---|
| `fact_sales` | `line_id`, `order_key`, `product_key`, `customer_key`, `geo_key`, `order_date`, `ship_date`, `sales`, `quantity`, `discount`, `profit`, `shipping_cost`, `days_to_ship` | `order_id`, `ship_mode`, `order_priority`, `is_outlier_sales`, `is_outlier_profit` |
| `dim_product` | `product_key` | `product_id`, `product_name`, `category`, `sub_category` |
| `dim_customer` | `customer_key` | `customer_name`, `segment` |
| `dim_geography` | `geo_key` | `country`, `state`, `region`, `market` |
| `fact_forecast` | the whole table (right-click the table → **Hide in report view**) | — |
| `Date` | `Month Number` | `Date`, `Year`, `Quarter`, `Month`, `Year Month`, `Month Start` |
| `_Measures` | nothing | all measures |

*Why each group is hidden:*

- **Keys** (`*_key`, `line_id`, `order_key`): numbers that only exist to connect tables.
  Nobody reads them, and summing them gives nonsense.
- **Numeric columns** (`sales`, `profit`, …): hidden so they can't be dragged into visuals and
  auto-summed. Every number goes through a measure instead. That's how you stop implicit
  measures like `Count of Sales` (which is what broke your old trend line).
- **`order_date`, `ship_date`**: dates are filtered and grouped through the `Date` table.
  If a visual used `fact_sales[order_date]` directly, it wouldn't filter the forecast table,
  and time-intelligence measures would behave differently. One way to pick dates keeps
  everything consistent.
- **`fact_forecast`**: its three numbers are reached through the forecast measures, and its
  dates through `Date`, so nothing in it needs to be visible.
- **`Month Number`**: only exists to sort `Month` correctly.

*Why some stay visible:* `order_id` is useful in detail tables (it's what a person would
look up). `ship_mode`, `order_priority` and the outlier flags are text or true/false labels,
used for slicers, filters and chart categories.

## Step 6 — Create a measures table and the measures

1. **Home → Enter Data**, name the table `_Measures`, click **Load** (leave the one empty column).
2. Create every measure from `DAX_Measures.md` in this table: select `_Measures` → **New measure**.
3. Set the format for each one (**Measure tools → Format**): currency for sales, profit and
   AOV; percentage for anything ending in `%`.
4. Delete the empty `Column1`. `_Measures` will move to the top of the Fields pane.

*Why a separate table:* all numbers in one place, easy to find and easy to review in an
interview: "here are all my measures."

## Step 7 — Check your numbers

Build a page whose only job is to show every measure so you can compare it with the
**Check your numbers** table at the bottom of `DAX_Measures.md`.

1. Switch to **Report view** (top icon in the left sidebar).
2. Add a new page (**+** at the bottom) and rename it `Checks` (double-click the tab).
   Make sure it has **no slicers** and the **Filters pane** has no filters on it.
3. **All-totals table.** Click **Table** in the Visualizations pane, then tick every measure
   in `_Measures` from `Total Sales` to `Shipping Cost % of Sales`. Because there's no
   category column, the table shows a single row: the grand total of each measure. Widen the
   visual so every column fits, then compare each value with the check table.
4. **By-year table.** Add a second **Table** visual with `Date[Year]`, `Total Sales`,
   `Sales PY` and `Sales YoY %`. Compare with the "Sales by year" line in `DAX_Measures.md`.
   2014 should show **26.3%**. Two rows look odd but are correct:
   - **2011** has a blank `Sales PY` and `Sales YoY %`: there's no 2010 to compare with.
   - **2015** appears with blank `Total Sales` but `Sales PY` = $4,300,041 (that's 2014's sales,
     shifted forward a year). `Sales YoY %` is blank because 2015 has no actual sales yet.

When everything matches, keep the page: right-click its tab → **Hide page**. It's hidden from
viewers but still there for you. Whenever you change the data or a measure, unhide it and
re-check. That's a habit worth mentioning in interviews.

If anything doesn't match, check (in this order): the column types (step 2), the relationship
directions (step 4), the Date table marking (step 3), and that the page has no filters.

*Why:* this is the same reconciliation idea as the Python `validate()` step. Proving that the
dashboard matches the source is what makes its numbers trustworthy.

## Step 8 — Save

Save as `Sales_Dashboard.pbix` in the project root.

> **Note:** Power BI stores the full path to each CSV. If you move the project folder,
> update the paths in **Transform Data → Data source settings → Change Source**.

---

**Done when:** the model view shows five tables connected to `fact_sales` in a star
(plus the forecast table linked to `Date`), there's a `_Measures` table, and every
number in the check table matches.
