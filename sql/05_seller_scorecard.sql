-- =====================================================================
-- 05_seller_scorecard.sql  -  Which sellers carry the business, and which hurt it?
-- =====================================================================

-- name: seller_pareto
-- How concentrated is revenue? (cumulative share with window functions)
WITH s AS (
    SELECT i.seller_id, SUM(i.price) AS gmv
    FROM order_items i
    JOIN order_facts f ON f.order_id = i.order_id
    WHERE f.counts_as_sale = 1
    GROUP BY i.seller_id
), ranked AS (
    SELECT seller_id, gmv,
           ROW_NUMBER() OVER (ORDER BY gmv DESC, seller_id)             AS seller_rank,
           COUNT(*)     OVER ()                              AS n_sellers,
           SUM(gmv)     OVER (ORDER BY gmv DESC
                              ROWS UNBOUNDED PRECEDING)      AS running_gmv,
           SUM(gmv)     OVER ()                              AS total_gmv
    FROM s
)
SELECT CASE WHEN seller_rank <= 0.01 * n_sellers THEN '1. Top 1%'
            WHEN seller_rank <= 0.10 * n_sellers THEN '2. Next 9% (to top 10%)'
            WHEN seller_rank <= 0.20 * n_sellers THEN '3. Next 10% (to top 20%)'
            WHEN seller_rank <= 0.50 * n_sellers THEN '4. Next 30% (to top 50%)'
            ELSE '5. Bottom 50%' END                     AS seller_tier,
       COUNT(*)                                          AS sellers,
       ROUND(SUM(gmv), 0)                                AS gmv_brl,
       ROUND(100.0 * SUM(gmv) / MAX(total_gmv), 1)       AS pct_of_gmv
FROM ranked
GROUP BY 1
ORDER BY 1;

-- name: seller_scorecard
-- Sellers with 30+ orders: volume, speed, quality. Flags who needs action.
WITH seller_orders AS (
    SELECT i.seller_id,
           i.order_id,
           SUM(i.price)                                   AS gmv,
           MAX(CASE WHEN o.order_delivered_carrier_date > i.shipping_limit_date
                    THEN 1 ELSE 0 END)                    AS missed_handover,
           MAX(f.is_late)                                 AS is_late,
           MAX(f.review_score)                            AS review_score
    FROM order_items i
    JOIN order_facts f ON f.order_id = i.order_id
    JOIN orders o      ON o.order_id = i.order_id
    WHERE f.counts_as_sale = 1
    GROUP BY i.seller_id, i.order_id
), agg AS (
    SELECT seller_id,
           COUNT(*)                                       AS orders,
           SUM(gmv)                                       AS gmv,
           AVG(missed_handover)                           AS handover_miss_rate,
           AVG(is_late)                                   AS late_rate,
           AVG(review_score)                              AS avg_review
    FROM seller_orders
    GROUP BY seller_id
    HAVING COUNT(*) >= 30
)
SELECT a.seller_id,
       s.seller_state,
       a.orders,
       ROUND(a.gmv, 0)                                    AS gmv_brl,
       ROUND(100 * a.handover_miss_rate, 1)               AS handover_miss_pct,
       ROUND(100 * a.late_rate, 1)                        AS late_pct,
       ROUND(a.avg_review, 2)                             AS avg_review,
       NTILE(4) OVER (ORDER BY a.gmv DESC, a.seller_id)                AS gmv_quartile,   -- 1 = biggest
       CASE WHEN a.late_rate >= 0.12 AND a.avg_review < 3.9 THEN 'Action: fix or restrict'
            WHEN a.late_rate >= 0.12 OR  a.avg_review < 3.9 THEN 'Watch'
            ELSE 'Healthy' END                            AS seller_status
FROM agg a
JOIN sellers s ON s.seller_id = a.seller_id
ORDER BY a.gmv DESC;

-- name: seller_status_summary
WITH sc AS (
    SELECT i.seller_id, i.order_id, SUM(i.price) AS gmv,
           MAX(f.is_late) AS is_late, MAX(f.review_score) AS review_score
    FROM order_items i JOIN order_facts f ON f.order_id = i.order_id
    WHERE f.counts_as_sale = 1
    GROUP BY i.seller_id, i.order_id
), agg AS (
    SELECT seller_id, COUNT(*) AS orders, SUM(gmv) AS gmv,
           SUM(is_late) AS late_orders, AVG(is_late) AS late_rate, AVG(review_score) AS avg_review
    FROM sc GROUP BY seller_id HAVING COUNT(*) >= 30
)
SELECT CASE WHEN late_rate >= 0.12 AND avg_review < 3.9 THEN 'Action: fix or restrict'
            WHEN late_rate >= 0.12 OR  avg_review < 3.9 THEN 'Watch'
            ELSE 'Healthy' END                         AS seller_status,
       COUNT(*)                                        AS sellers,
       SUM(orders)                                     AS orders,
       ROUND(SUM(gmv), 0)                              AS gmv_brl,
       SUM(late_orders)                                AS late_orders,
       ROUND(100.0 * SUM(late_orders) / SUM(SUM(late_orders)) OVER (), 1) AS pct_of_scored_late_orders
FROM agg
GROUP BY 1
ORDER BY 1;
