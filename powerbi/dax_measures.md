# DAX measures

Create an empty table to hold measures: **Home > Enter data**, name it `_Measures`, load it,
then add each measure below with **New measure**. Set the format shown in brackets.

The "Check" column is the value the measure should show with no filters. If yours matches,
your model and relationships are right.

## Core business

```DAX
Orders = CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[counts_as_sale] = 1 )
-- [Whole number]  Check: 97,910

GMV = CALCULATE ( SUM ( fact_orders[item_value] ), fact_orders[counts_as_sale] = 1 )
-- [Currency R$, 0 decimals]  Check: R$13,449,530

AOV = DIVIDE ( [GMV], [Orders] )
-- [Currency R$, 2 decimals]  Check: R$137.37

Customers = CALCULATE ( DISTINCTCOUNT ( fact_orders[customer_key] ), fact_orders[counts_as_sale] = 1 )
-- [Whole number]

Freight % of GMV =
DIVIDE (
    CALCULATE ( SUM ( fact_orders[freight_value] ), fact_orders[counts_as_sale] = 1 ),
    [GMV]
)
-- [Percentage, 1 decimal]  Check: 16.6%

GMV MoM % =
VAR CurrentGMV = [GMV]
VAR PrevGMV = CALCULATE ( [GMV], DATEADD ( dim_date[date], -1, MONTH ) )
RETURN DIVIDE ( CurrentGMV - PrevGMV, PrevGMV )
-- [Percentage, 1 decimal]  use with dim_date[month_start] on the axis

GMV YoY % =
VAR CurrentGMV = [GMV]
VAR PrevGMV = CALCULATE ( [GMV], SAMEPERIODLASTYEAR ( dim_date[date] ) )
RETURN DIVIDE ( CurrentGMV - PrevGMV, PrevGMV )
-- [Percentage, 1 decimal]
```

## Delivery & reviews

```DAX
Delivered Orders = CALCULATE ( COUNTROWS ( fact_orders ), NOT ISBLANK ( fact_orders[is_late] ) )
-- [Whole number]  Check: 96,203

Late Orders = CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[is_late] = 1 )
-- [Whole number]  Check: 6,531

Late Rate = DIVIDE ( [Late Orders], [Delivered Orders] )
-- [Percentage, 1 decimal]  Check: 6.8%

Avg Delivery Days = AVERAGE ( fact_orders[delivery_days] )
-- [Decimal, 1]  Check: 12.5

Avg Review = AVERAGE ( fact_orders[review_score] )
-- [Decimal, 2]  Check: 4.07

Bad Reviews = CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[review_score] <= 2 )
-- [Whole number]

Bad Review Rate =
DIVIDE ( [Bad Reviews], CALCULATE ( COUNTROWS ( fact_orders ), NOT ISBLANK ( fact_orders[review_score] ) ) )
-- [Percentage, 1 decimal]

Bad Review Rate (Late) = CALCULATE ( [Bad Review Rate], fact_orders[is_late] = 1 )
-- Check (with delivered orders only): 62.9%

Bad Review Rate (On time) = CALCULATE ( [Bad Review Rate], fact_orders[is_late] = 0 )
-- Check: 9.5%

Share of Bad Reviews from Late Orders =
DIVIDE (
    CALCULATE ( [Bad Reviews], fact_orders[is_late] = 1 ),
    CALCULATE ( [Bad Reviews], NOT ISBLANK ( fact_orders[is_late] ) )
)
-- [Percentage, 1 decimal]  Check: 32.5%

Handover Miss Rate =
DIVIDE (
    CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[seller_missed_handover] = 1 ),
    CALCULATE ( COUNTROWS ( fact_orders ), NOT ISBLANK ( fact_orders[seller_missed_handover] ) )
)
-- [Percentage, 1 decimal]

Late Rate 3M Rolling =
CALCULATE (
    [Late Rate],
    DATESINPERIOD ( dim_date[date], MAX ( dim_date[date] ), -3, MONTH )
)
-- [Percentage, 1 decimal]
```

## Sellers & categories (use fact_order_items)

```DAX
Item GMV = CALCULATE ( SUM ( fact_order_items[price] ), fact_order_items[counts_as_sale] = 1 )
-- [Currency R$]  Check: R$13,449,530 (same as GMV - good reconciliation test)

Seller Orders = CALCULATE ( DISTINCTCOUNT ( fact_order_items[order_id] ), fact_order_items[counts_as_sale] = 1 )

Seller Late Rate =
DIVIDE (
    CALCULATE ( DISTINCTCOUNT ( fact_order_items[order_id] ), fact_order_items[is_late] = 1 ),
    CALCULATE ( DISTINCTCOUNT ( fact_order_items[order_id] ), NOT ISBLANK ( fact_order_items[is_late] ) )
)

Seller Avg Review = AVERAGE ( fact_order_items[review_score] )

GMV Share of Total = DIVIDE ( [Item GMV], CALCULATE ( [Item GMV], ALL ( dim_seller ), ALL ( dim_product ) ) )
-- [Percentage, 1 decimal]

Seller Status =
VAR LateR = [Seller Late Rate]
VAR Rev = [Seller Avg Review]
RETURN
    SWITCH (
        TRUE (),
        [Seller Orders] < 30, "Too few orders",
        LateR >= 0.12 && Rev < 3.9, "Action",
        LateR >= 0.12 || Rev < 3.9, "Watch",
        "Healthy"
    )
-- text measure for the seller table; thresholds match the Excel scorecard

Seller GMV Rank = RANKX ( ALL ( dim_seller[seller_id] ), [Item GMV], , DESC, DENSE )
```

## Card subtitle (dynamic text for storytelling)

```DAX
Headline Late Story =
"Late orders are " & FORMAT ( [Late Rate], "0.0%" ) & " of deliveries but cause "
    & FORMAT ( [Share of Bad Reviews from Late Orders], "0%" ) & " of all 1-2 star reviews"
```
