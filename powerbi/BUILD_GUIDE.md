# Power BI build guide (about 60-90 minutes)

You will build a 4-page report: **Executive Overview, Delivery & Reviews, Seller Scorecard,
Categories & Payments**. Save it as `powerbi/olist_delivery_dashboard.pbix`, then export
`powerbi/dashboard_page1.png` ... `page4.png` (File > Export > PDF, or screenshot) for the README.

## 0. Get the data

From the project root:

```powershell
python scripts/download_data.py
python src/clean.py
python src/run_sql.py
python src/export_powerbi.py
```

This writes 6 CSVs to `powerbi/data/`.

## 1. Load and type the data

1. Power BI Desktop > **Get data > Text/CSV** > load all 6 files in `powerbi/data/`.
2. In **Transform data** (Power Query), check types:
   - `fact_orders[purchase_date]`, `fact_order_items[purchase_date]`, `dim_date[date]`, `dim_date[month_start]` -> **Date**
   - `item_value`, `freight_value`, `price` -> **Decimal number**
   - `is_late`, `seller_missed_handover`, `counts_as_sale`, `review_score` -> **Whole number**
   - Zip-like or ID columns stay **Text**
3. **Close & Apply.**
4. **View > Themes > Browse for themes** > pick `powerbi/olist_theme.json`.

## 2. Model (Model view)

Create these relationships (all **many-to-one, single direction**, from fact to dim):

| From (many)                    | To (one)               |
|--------------------------------|------------------------|
| fact_orders[purchase_date]     | dim_date[date]         |
| fact_orders[state_code]        | dim_state[state_code]  |
| fact_order_items[purchase_date]| dim_date[date]         |
| fact_order_items[state_code]   | dim_state[state_code]  |
| fact_order_items[product_id]   | dim_product[product_id]|
| fact_order_items[seller_id]    | dim_seller[seller_id]  |

Then: select `dim_date` > **Table tools > Mark as date table** > column `date`.
Sort `dim_date[month_name]` by `month_num` (Column tools > Sort by column).
Set `dim_state[map_location]` data category to **Place**.

## 3. Measures

Add every measure in `dax_measures.md`. Put a card with `[GMV]` on the canvas and confirm it
shows **R$13,449,530**. If not, recheck step 1 types.

## 4. Pages

Global layout for every page: title text box top-left (the **insight**, not the topic),
slicers in one row under it (`dim_date[year_month]` as a range slider, `dim_state[region]`),
visuals below. Keep 3-5 visuals per page.

### Page 1 - Executive Overview
Title: *"Olist grew GMV 2.4x year on year - but late deliveries doubled"*
- 5 KPI cards: `[GMV]`, `[Orders]`, `[AOV]`, `[Avg Review]`, `[Late Rate]`
- Clustered column: axis `dim_date[month_start]`, value `[GMV]`
- Line chart: axis `dim_date[month_start]`, value `[Late Rate]` and `[Late Rate 3M Rolling]`
  (a separate chart under the GMV chart - **do not** put both on one dual axis)
- Card with `[Headline Late Story]` as a subtitle

### Page 2 - Delivery & Reviews
Title: *"Late orders are 7% of deliveries but 32% of 1-2 star reviews"*
- Column chart: axis `fact_orders[delivery_timing]` (filter out "Not delivered"), value `[Bad Review Rate]`.
  Conditional colour: late buckets orange, others grey.
- Filled map or bar: `dim_state[state_name]` with `[Late Orders]`, tooltip `[Late Rate]`, `[Avg Delivery Days]`
- Table: `dim_state[state_code]`, `[Delivered Orders]`, `[Late Orders]`, `[Late Rate]`, `[Avg Review]`
  sorted by `[Late Orders]` desc
- Two cards: `[Bad Review Rate (Late)]` vs `[Bad Review Rate (On time)]`

### Page 3 - Seller Scorecard
Title: *"Top 10% of sellers make 67% of GMV; 46 sellers need action"*
- Table: `dim_seller[seller_id]`, `dim_seller[seller_state]`, `[Seller Orders]`, `[Item GMV]`,
  `[Seller Late Rate]`, `[Seller Avg Review]`, `[Seller Status]`.
  Visual-level filter: `[Seller Orders]` is greater than or equal to 30.
  Conditional formatting on `[Seller Late Rate]` (background, red above 12%).
- Scatter: X `[Seller Late Rate]`, Y `[Seller Avg Review]`, size `[Item GMV]`, details `dim_seller[seller_id]`
  (same 30+ orders filter). Add constant lines at X = 0.12 and Y = 3.9 (Analytics pane).
- Card: `[Handover Miss Rate]`

### Page 4 - Categories & Payments
Title: *"Bulky home categories pay the most freight and get the lowest reviews"*
- Bar: `dim_product[category]` top 10 by `[Item GMV]` (Top N filter)
- Table: category, `[Item GMV]`, `[GMV Share of Total]`, `[Seller Avg Review]`
- Donut or bar: `fact_orders[main_payment_type]` by `[GMV]`
- Column: `fact_orders[installments]` by `[Orders]`

## 5. Finish

- Add a small text box on each page: *"Source: Olist public dataset, Jan 2017 - Aug 2018"*.
- Hide the ID columns and helper fields from report view (right-click > Hide in report view).
- Save, export page screenshots to `powerbi/`, and add them to the README
  (replace the line `<!-- POWER BI SCREENSHOTS -->`).
- Commit: `git add powerbi/*.pbix powerbi/*.png README.md` then `git commit -m "Add Power BI dashboard"`.

## Interview talking points

- *Why a star schema?* Facts hold events (orders, items), dimensions hold descriptions (date, seller,
  state). Filters flow one way from dimension to fact, which keeps measures fast and correct.
- *Why two fact tables?* Orders answer customer questions (late rate, reviews). Items answer
  seller and category questions, because one order can contain several sellers and categories.
- *Why a date table?* Time-intelligence functions like `DATEADD` and `SAMEPERIODLASTYEAR` need a
  complete, marked calendar.
