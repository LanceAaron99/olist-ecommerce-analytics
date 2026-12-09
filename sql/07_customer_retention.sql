-- =====================================================================
-- 07_customer_retention.sql  -  Do customers come back?
-- Uses customer_unique_id (one real person), NOT customer_id (one per order).
-- =====================================================================

-- name: repeat_rate_overall
WITH per_customer AS (
    SELECT customer_unique_id, COUNT(*) AS orders
    FROM order_facts
    WHERE counts_as_sale = 1
    GROUP BY customer_unique_id
)
SELECT COUNT(*)                                                  AS customers,
       SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END)               AS repeat_customers,
       ROUND(100.0 * AVG(CASE WHEN orders > 1 THEN 1 ELSE 0 END), 2) AS repeat_rate_pct,
       ROUND(AVG(orders), 3)                                     AS orders_per_customer
FROM per_customer;

-- name: cohort_retention
-- For each first-purchase month: what share bought again within 90 / 180 days?
WITH firsts AS (
    SELECT customer_unique_id,
           MIN(order_purchase_timestamp) AS first_ts
    FROM order_facts
    WHERE counts_as_sale = 1
    GROUP BY customer_unique_id
), next_order AS (
    SELECT f.customer_unique_id,
           f.first_ts,
           MIN(o.order_purchase_timestamp) AS second_ts
    FROM firsts f
    LEFT JOIN order_facts o
           ON o.customer_unique_id = f.customer_unique_id
          AND o.order_purchase_timestamp > f.first_ts
          AND o.counts_as_sale = 1
    GROUP BY f.customer_unique_id, f.first_ts
)
SELECT CAST(DATE_TRUNC('month', first_ts) AS DATE)                    AS cohort_month,
       COUNT(*)                                                       AS new_customers,
       ROUND(100.0 * AVG(CASE WHEN second_ts <= first_ts + INTERVAL '90 days'  THEN 1 ELSE 0 END), 2) AS repeat_90d_pct,
       ROUND(100.0 * AVG(CASE WHEN second_ts <= first_ts + INTERVAL '180 days' THEN 1 ELSE 0 END), 2) AS repeat_180d_pct
FROM next_order
WHERE first_ts < TIMESTAMP '2018-03-01'      -- cohorts with a full 180-day window
GROUP BY 1
ORDER BY 1;

-- name: repeat_by_first_experience
-- Does a bad first order make customers less likely to return?
WITH ranked AS (
    SELECT customer_unique_id, order_purchase_timestamp, is_late, review_score,
           ROW_NUMBER() OVER (PARTITION BY customer_unique_id
                              ORDER BY order_purchase_timestamp, order_id) AS order_seq,
           COUNT(*)     OVER (PARTITION BY customer_unique_id)   AS total_orders
    FROM order_facts
    WHERE counts_as_sale = 1
)
SELECT CASE WHEN review_score <= 2 THEN '1-2 stars'
            WHEN review_score = 3  THEN '3 stars'
            WHEN review_score >= 4 THEN '4-5 stars'
            ELSE 'No review' END                                   AS first_order_review,
       COUNT(*)                                                    AS customers,
       ROUND(100.0 * AVG(CASE WHEN total_orders > 1 THEN 1 ELSE 0 END), 2) AS repeat_rate_pct
FROM ranked
WHERE order_seq = 1
GROUP BY 1
ORDER BY 1;

-- name: rfm_segments
-- Recency / Frequency / Monetary scoring with NTILE (5 = best).
WITH base AS (
    SELECT customer_unique_id,
           MAX(purchase_date)                                AS last_purchase,
           COUNT(*)                                          AS frequency,
           SUM(item_value)                                   AS monetary
    FROM order_facts
    WHERE counts_as_sale = 1
    GROUP BY customer_unique_id
), scored AS (
    SELECT *,
           DATE '2018-09-01' - last_purchase                 AS recency_days,
           NTILE(5) OVER (ORDER BY last_purchase, customer_unique_id)            AS r_score,
           NTILE(5) OVER (ORDER BY monetary, customer_unique_id)                 AS m_score
    FROM base
)
SELECT CASE WHEN frequency > 1 AND r_score >= 4           THEN '1. Loyal & active'
            WHEN frequency > 1                            THEN '2. Repeat, going quiet'
            WHEN r_score >= 4 AND m_score >= 4            THEN '3. New big spenders'
            WHEN r_score >= 4                             THEN '4. New, low spend'
            WHEN m_score >= 4                             THEN '5. Lapsed big spenders'
            ELSE                                               '6. Lapsed one-timers' END AS segment,
       COUNT(*)                                          AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_customers,
       ROUND(SUM(monetary), 0)                           AS gmv_brl,
       ROUND(100.0 * SUM(monetary) / SUM(SUM(monetary)) OVER (), 1) AS pct_gmv,
       ROUND(AVG(recency_days), 0)                       AS avg_recency_days
FROM scored
GROUP BY 1
ORDER BY 1;
