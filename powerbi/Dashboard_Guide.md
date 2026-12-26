# ProfitPulse — Report Pages Guide (Stage 3)

This builds the report on top of the Stage 2 model. Do `Model_Guide.md` first.
Before you start, update the measures that changed in Stage 3 (`DAX_Measures.md`):
`Sales YoY %`, `Sales MoM %`, the three forecast measures, and the two new
Pareto measures in section 5.

Each page answers **one question**. If a visual doesn't help answer it, it doesn't go on the page.

| Page | Question it answers |
|---|---|
| 1. Overview | How is the business doing, and where is it heading? |
| 2. Products | Which products drive sales, and which ones lose money? |
| 3. Markets | Where do we sell, and where are margins weak? |
| 4. Customers | Who buys, and are any customers unprofitable? |

The Anomalies page is rebuilt in Stage 6, and the Insights page is added in Stage 4.
Delete the old pages if you copied them across.

---

## Before the pages: three settings

1. **Set the country's data category.** Select `dim_geography[country]` → **Column tools →
   Data category → Country/Region**. Do the same for `state` (**State or Province**).
   *Why:* it tells the map these are places, not plain text, so it doesn't confuse
   "Georgia" the country with Georgia the US state.
2. **Pick one theme.** **View → Themes** → choose a light theme (e.g. *Default* or *Accessible
   default*). *Why:* a light background is easier to read and prints well. One theme keeps
   every page's colours consistent, with no hand-picked colours on individual visuals.
3. **Enable map visuals if needed.** If the Map visual shows a warning, go to **File → Options
   → Security → Map and Filled Map visuals** and tick it.

---

## Slicers (shared by every page)

On Page 1, add four **Slicer** visuals in a row along the top, each set to **Dropdown** style
(Format → Slicer settings → Style):

| Slicer | Field |
|---|---|
| Year | `Date[Year]` |
| Market | `dim_geography[market]` |
| Category | `dim_product[category]` |
| Segment | `dim_customer[segment]` |

Then **View → Sync slicers**. For each slicer, tick both **Sync** and **Visible** for pages
1–4. Copy-paste the slicers onto each new page as you create it; Power BI asks whether to sync
them. Say **Sync**.

*Why dropdowns:* they take one line of space instead of a tall list.
*Why sync:* when someone picks "EU" on the Overview, every page should show EU. Otherwise
pages silently disagree.
*Why these four work everywhere:* each slicer filters a dimension table, and the dimension
filters `fact_sales`. That's the star schema from Stage 2 doing its job.

---

## Page 1 — Overview

**Question:** How is the business doing, and where is it heading?

### KPI cards (one row under the slicers)

Add six **Card** visuals: `Total Sales`, `Total Profit`, `Profit Margin %`, `Total Orders`,
`AOV`, `Sales YoY %`.

For `Sales YoY %`, set the card's title to *Sales growth vs last year*. It shows a value only
when one year is selected in the Year slicer. Add a small text box under it: *Select a year*.

*Why cards first:* people read top-left first. The headline numbers go there.

### Monthly sales vs forecast (Line chart, full width)

- **X-axis:** `Date[Month Start]`
- **Y-axis:** `Total Sales`, `Forecast Sales`, `Forecast Lower 95%`, `Forecast Upper 95%`

Format it:

- **X-axis → Type: Continuous**, so months are evenly spaced as real time.
- **Lines:** make `Total Sales` a solid dark line, `Forecast Sales` dashed, and both 95% lines
  thin, light grey and dotted.
- **Title:** *Monthly sales and 3-month forecast*. **Subtitle:** *Forecast shown for total
  company sales only (hidden when a market, product or segment filter is on).*

Then stop the Year slicer from cutting the history: select the **Year slicer** → **Format →
Edit interactions**. Icons appear on every other visual. On the line chart, click the
**⊘ None** icon. Click **Edit interactions** again to finish.

*Why "None" here:* the trend chart's job is to show the whole history plus the forecast.
If picking 2014 cut it to 12 months, the forecast would lose its context. The cards still
respond to the Year slicer.

*Why the forecast hides under filters:* the forecast was made for total sales. Comparing it
with one market's sales would be meaningless. The measures return blank in that case (see
section 4 of `DAX_Measures.md`). The subtitle tells the reader why the line disappears.

*Why the dashed and grey lines:* the reader should see at a glance what's real (solid), what's
predicted (dashed) and how uncertain it is (grey band).

### Sales and margin by category (Line and clustered column chart)

- **X-axis:** `dim_product[category]`
- **Column y-axis:** `Total Sales`
- **Line y-axis:** `Profit Margin %`
- **Title:** *Sales and profit margin by category*

*Why a combo chart:* it answers "which category sells most?" and "which earns most per
dollar?" together. Those aren't the same thing. This replaces the old donut chart: donuts
show shares, but people compare angles badly, and a donut can't show margin.

---

## Page 2 — Products

**Question:** Which products drive sales, and which ones lose money?

### Pareto chart by sub-category (Line and clustered column chart)

- **X-axis:** `dim_product[sub_category]`
- **Column y-axis:** `Total Sales`
- **Line y-axis:** `Cumulative Sales %`
- Sort by `Total Sales`, descending (**…** on the visual → **Sort axis**).
- **Title:** *Sales concentration by sub-category (Pareto)*

*How to read it:* the bars are each sub-category's sales, biggest first. The line climbs
toward 100%. Where it crosses 80% tells you how many sub-categories make up most of the sales.

*Why sub-category, not product:* there are 10,768 products. A chart with 10,768 bars can't be
read. The product-level fact goes in a card instead:

### Card: `Top 20% Products Sales Share`

Title: *Sales from the top 20% of products*. Expected value: **69.7%**.

*Why this matters:* the old README claimed "80/20". The real figure is about 70/20. Sales are
concentrated, but less than the rule of thumb suggests. Measuring instead of assuming is the point.

### Profit by sub-category (Clustered bar chart)

- **Y-axis:** `dim_product[sub_category]`
- **X-axis:** `Total Profit`
- Sort by `Total Profit`, **ascending**, so the worst is at the top.
- **Bars → Colour → fx** (conditional formatting) → **Rules**: if value < 0 → red; if
  value ≥ 0 → your theme's main colour.
- **Title:** *Profit by sub-category*

*Why:* this is the page's key finding. **Tables is the only sub-category that loses money
(−$64K).** Sorting ascending plus a red bar makes it impossible to miss.

### Biggest loss-making products (Table)

- **Columns:** `dim_product[product_name]`, `dim_product[sub_category]`, `Total Sales`,
  `Total Profit`, `Profit Margin %`, `Avg Discount`
- **Filters pane → `product_name` → Filter type: Top N → Show items: Bottom 10 → By value:
  `Total Profit`**
- `Total Profit` column → **Conditional formatting → Font colour**: red for negatives.
- **Title:** *10 biggest loss-making products*

*Why include Avg Discount:* look at it. Most of the 10 biggest loss-makers average **28% to 58%**
discount, against **14.3%** across all sales. That sets up the Stage 4 discount analysis.
Rename the `product_name` and `sub_category` columns in the visual (double-click them in the
**Columns** box) to *Product* and *Sub-category*, and sort the table by `Total Profit`, ascending.

*Why the treemap is gone:* treemaps compare areas, which people judge poorly, and with
thousands of products the labels disappear. Ranked bars do the same job clearly.

---

## Page 3 — Markets

**Question:** Where do we sell, and where are margins weak?

### Sales map (Map visual)

- **Location:** `dim_geography[country]`
- **Bubble size:** `Total Sales`
- **Tooltips:** `Total Profit`, `Profit Margin %`
- **Bubbles → Colours → fx → Gradient** based on `Profit Margin %` (low = red, high = green).
- **Title:** *Sales by country (bubble = sales, colour = margin)*

*Why country, not state:* this is global data across 147 countries. States mean different
things in different countries and the map gets crowded. Country is the level a regional
manager would act on.

### Sales and margin by market (Line and clustered column chart)

- **X-axis:** `dim_geography[market]`, sorted by `Total Sales` descending
- **Column y-axis:** `Total Sales`
- **Line y-axis:** `Profit Margin %`
- **Title:** *Sales and profit margin by market*

*What to notice:* **EMEA's margin is 5.4%, under half of most other markets.**

### Margin by market and category (Matrix)

- **Rows:** `dim_geography[market]`
- **Columns:** `dim_product[category]`
- **Values:** `Profit Margin %`
- **Cell elements → Background colour → fx → Gradient**: lowest = red, middle (number
  **0.116**, the overall margin) = white, highest = green.
- **Title:** *Profit margin by market and category*

*Why centre the colours on 11.6%:* white means "average", red means "below average", green means
"above". The reader sees where the problem is without reading a single number.

*Why the funnel is gone:* a funnel shows stages a customer moves through (visit → cart →
purchase). Regions aren't stages. A sorted bar chart shows the same ranking correctly.

---

## Page 4 — Customers

**Question:** Who buys, and are any customers unprofitable?

### KPI cards

Add three **Card** visuals (not the *KPI* visual): `Customers`, `Sales per Customer`,
`Profitable Orders %`.

*Why Card, not KPI:* the KPI visual compares a value with a **target** and needs a trend axis.
We have no targets, so a plain Card is the right choice.

### Sales and margin by segment (Line and clustered column chart)

- **X-axis:** `dim_customer[segment]`
- **Column y-axis:** `Total Sales` · **Line y-axis:** `Profit Margin %`

### Customer profitability (Scatter chart)

- **Values:** `dim_customer[customer_name]` (this is what makes one dot per customer; without
  it you get a single dot)
- **X-axis:** `Total Sales`
- **Y-axis:** `Total Profit`
- Leave **Size** empty. Every customer has 24–41 orders, so sizing by orders makes every
  bubble roughly the same size and they just cover each other.
- **Markers → Shape → Size:** small (about 4–5), **Transparency:** about 40%, so overlapping
  dots show up as darker areas instead of one solid blob.
- **Markers → Colour → fx → Rules** on `Total Profit`: if value < 0 → red, otherwise → grey.
- **Analytics pane (magnifying glass icon) → Y-axis constant line → Value 0**, labelled
  *Break-even*.
- **Title:** *Customer sales vs profit (each dot = one customer)*

*Why the dots cluster:* most customers look alike. 90% of them have $8.6K–$25K in sales and
−$555 to $4.3K in profit. That's a real feature of this dataset, not a mistake. The point of
this chart isn't the cluster, it's the red dots under the break-even line.

*What to notice:* **67 of 795 customers lost money overall.** They're the dots below the line.

### Active customers over time (Line chart)

- **X-axis:** `Date[Month Start]`, with **X-axis → Type: Continuous** (a real time axis, so
  months always appear in date order)
- **Y-axis:** `Customers`
- **Title:** *Active customers per month*

### Why there's no cohort chart any more

A cohort chart groups customers by when they first bought, then tracks how many come back.
In this dataset **every one of the 795 customers placed their first order in 2011**, and the
median customer places 32 orders. Every cohort starts in 2011, so there's nothing to compare.

Add a small text box on this page: *Note: all customers were acquired in 2011, so cohort
retention analysis isn't meaningful for this dataset.*

*Why say so instead of hiding it:* recognising when an analysis doesn't fit the data is a real
analyst skill. It's a good interview answer to "why didn't you do cohort analysis?"

---

## Finishing touches (every page)

### Layout: be consistent (the grid below is one option)

The numbers below are a starting point, not a rule. If you prefer your own layout, keep it, as
long as it passes the consistency checks under **How to check your alignment**: same slicer
position on every page, equal gaps, matching edges and heights within a row.

To use exact positions, select a visual → **Format pane → General →
Properties → Size and position**, and type exact numbers. The page is **1280 × 720** by
default (check under **Format page → Canvas settings**).

Use one grid on every page: a **20 px** margin around the edge and a **16 px** gap between
visuals.

| Row | Y position | Height | What goes there |
|---|---|---|---|
| Title | 12 | 44 | Page title text box (X 20, width 600) |
| Slicers | 12 | 44 | 4 slicers on the right of the title: X = 660, 815, 970, 1125, width 135 each |
| Cards | 72 | 96 | KPI cards |
| Main visual | 184 | 260 | The page's biggest chart |
| Bottom row | 460 | 240 | One or two supporting visuals |

For a row of visuals, width = (1240 − 16 × gaps) ÷ number of visuals:

| Visuals in the row | Width each | X positions |
|---|---|---|
| 6 cards | 193 | 20, 229, 438, 647, 856, 1065 |
| 3 cards | 403 | 20, 439, 858 |
| 2 visuals | 612 | 20, 648 |
| 1 visual | 1240 | 20 |

(Small rounding differences of 1–2 px are fine.)

*Why a grid:* when every edge lines up and every gap is the same, the page looks designed.
Uneven gaps make a dashboard look unfinished even when the numbers are right.

### How to check your alignment

- **View → Gridlines** and **Snap to grid**: shows a dotted grid and makes visuals jump to it.
- Select two or more visuals (Ctrl + click) → **Format → Align → Align top** (for a row) or
  **Align left** (for a column), then **Distribute horizontally** to even out the gaps.
- Click each visual in turn and read its numbers in **Size and position**: visuals in the same
  row should share the same Y and height.
- **View → Selection pane** lists every object on the page, including hidden or stacked ones you
  might have forgotten.

### Other touches

- **Page title** as a text box at the top left: the page name plus its question in smaller text.
- **Titles say what the chart shows**, not just the field names ("Profit by sub-category",
  not "Sum of profit by sub_category").
- **Tooltips:** for any visual, drag `Profit Margin %` into its **Tooltips** box so hovering
  shows margin everywhere.

## Common fixes (from the first review)

- **Lines: straight, not smooth.** Every line chart and combo chart → **Format → Lines →
  Interpolation type → Linear** (or turn off *Smooth*). A smoothed line curves between points,
  so it shows values that don't exist and overshoots real peaks.
- **A line across categories:** in these three combo charts, set the `Profit Margin %` line's
  **Stroke width to 0**, turn **Markers on** and add **Data labels**:
  - Overview → *Sales and profit margin by category*
  - Markets → *Sales and profit margin by market*
  - Customers → *Sales and profit margin by segment*

  A line joining Technology to Furniture suggests a trend between them; there isn't one.
  **Exception: keep the line on the Products Pareto chart** (straight, not smooth). There the
  bars are sorted biggest first and the line is a running total, so each point really does
  build on the one before it.
- **Secondary axis starts at 0:** **Secondary y-axis → Range → Minimum 0** on the same three
  combo charts:
  - Overview → by category (currently starts at 6%)
  - Markets → by market (currently starts at 5%)
  - Customers → by segment (currently starts at 11.5%, the worst one)

  If the axis starts at 11.5%, a 0.5-point difference between segments looks huge. The Products
  Pareto chart already runs 0–100%, so leave it.
- **Cards show real precision:** select a card → **Callout value → Display units**. Use
  **Millions, 2 decimals** for sales and profit ($12.64M, $1.47M) and **None** for orders
  (25,754). "$1M" hides a 47% difference.
- **Number grouping:** if totals show as `1,43,675`, the file is using Indian digit grouping.
  Set **File → Options → Current file → Regional settings → Locale for import → English
  (United States)**, then re-pick **$ English (United States)** in each currency measure's format.
- **Every column y-axis uses a measure.** If a chart says "Count of …", a column was dragged in
  instead of a measure. Remove it and add the measure.

## Check the pages

With no slicers set, compare against these values:

- Overview cards: Sales **$12,642,905**, Profit **$1,469,035**, Margin **11.6%**, Orders
  **25,754**, AOV **$490.91**. Pick 2014 in the Year slicer: YoY **26.3%**.
- Pareto line: Phones **13.5%**, Tables **78.0%**, Labels **100%**.
- Top 20% card: **69.7%**.
- Tables profit: **−$64,083**.
- EMEA margin: **5.4%**.

Then test the slicers: pick **EMEA** in Market. Every visual on every page should change, and
the forecast lines on the Overview should disappear, with the subtitle explaining why.

Save the file.
