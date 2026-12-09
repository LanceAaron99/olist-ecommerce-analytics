-- =====================================================================
-- 03_business_kpis.sql  -  How big is the business and how fast is it growing?
-- =====================================================================

-- name: headline_kpis
SELECT COUNT(*)                                                    AS orders,
       COUNT(DISTINCT customer_unique_id)                          AS customers,
       ROUND(SUM(item_value * counts_as_sale), 0)                  AS gmv_brl,
       ROUND(SUM(item_value * counts_as_sale) / SUM(counts_as_sale), 2) AS avg_order_value_brl,
       ROUND(SUM(freight_value * counts_as_sale) / SUM(item_value * counts_as_sale) * 100, 1)
                                                                   AS freight_pct_of_gmv,
       ROUND(AVG(review_score), 2)                                 AS avg_review_score,
       ROUND(100.0 * AVG(is_late), 1)                              AS late_delivery_pct,
       ROUND(AVG(delivery_days), 1)                                AS avg_delivery_days
FROM order_facts;

-- name: monthly_kpis
WITH m AS (
    SELECT order_month,
           SUM(counts_as_sale)                      AS orders,
           SUM(item_value * counts_as_sale)         AS gmv,
           AVG(review_score)                        AS avg_review,
           AVG(is_late)                             AS late_rate
    FROM order_facts
    GROUP BY order_month
)
SELECT order_month,
       orders,
       ROUND(gmv, 0)                                                    AS gmv_brl,
       ROUND(gmv / orders, 2)                                           AS aov_brl,
       ROUND(100.0 * (gmv - LAG(gmv) OVER (ORDER BY order_month))
             / LAG(gmv) OVER (ORDER BY order_month), 1)                 AS gmv_mom_growth_pct,
       ROUND(100.0 * (gmv - LAG(gmv, 12) OVER (ORDER BY order_month))
             / LAG(gmv, 12) OVER (ORDER BY order_month), 1)             AS gmv_yoy_growth_pct,
       ROUND(avg_review, 2)                                             AS avg_review,
       ROUND(100 * late_rate, 1)                                        AS late_pct
FROM m
ORDER BY order_month;

-- name: same_period_growth
-- Fair year-over-year comparison: Jan-Aug 2017 vs Jan-Aug 2018
SELECT EXTRACT(YEAR FROM order_month)               AS yr,
       SUM(counts_as_sale)                          AS orders,
       ROUND(SUM(item_value * counts_as_sale), 0)   AS gmv_brl,
       ROUND(AVG(review_score), 2)                  AS avg_review,
       ROUND(100.0 * AVG(is_late), 1)               AS late_pct
FROM order_facts
WHERE EXTRACT(MONTH FROM order_month) <= 8
GROUP BY EXTRACT(YEAR FROM order_month)
ORDER BY yr;
