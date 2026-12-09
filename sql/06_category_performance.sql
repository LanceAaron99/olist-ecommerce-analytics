-- =====================================================================
-- 06_category_performance.sql  -  Where does revenue come from, and at what cost?
-- =====================================================================

-- name: category_performance
WITH c AS (
    SELECT p.category,
           COUNT(DISTINCT i.order_id)             AS orders,
           SUM(i.price)                           AS gmv,
           SUM(i.freight_value)                   AS freight,
           AVG(i.price)                           AS avg_item_price
    FROM order_items i
    JOIN products p    ON p.product_id = i.product_id
    JOIN order_facts f ON f.order_id   = i.order_id
    WHERE f.counts_as_sale = 1
    GROUP BY p.category
), q AS (
    SELECT p.category,
           AVG(f.review_score)                    AS avg_review,
           AVG(f.is_late)                         AS late_rate
    FROM (SELECT DISTINCT order_id, product_id FROM order_items) i
    JOIN products p    ON p.product_id = i.product_id
    JOIN order_facts f ON f.order_id   = i.order_id
    GROUP BY p.category
)
SELECT c.category,
       c.orders,
       ROUND(c.gmv, 0)                                      AS gmv_brl,
       ROUND(100.0 * c.gmv / SUM(c.gmv) OVER (), 1)         AS pct_of_gmv,
       RANK() OVER (ORDER BY c.gmv DESC)                    AS gmv_rank,
       ROUND(c.avg_item_price, 2)                           AS avg_item_price,
       ROUND(100.0 * c.freight / c.gmv, 1)                  AS freight_pct_of_price,
       ROUND(q.avg_review, 2)                               AS avg_review,
       ROUND(100 * q.late_rate, 1)                          AS late_pct
FROM c JOIN q ON q.category = c.category
ORDER BY c.gmv DESC;

-- name: freight_burden_by_state
-- Customers far from the seller hubs pay much more freight per BRL of product.
SELECT f.customer_state,
       COUNT(DISTINCT f.order_id)                           AS orders,
       ROUND(SUM(i.freight_value) / SUM(i.price) * 100, 1)  AS freight_pct_of_price,
       ROUND(AVG(f.delivery_days), 1)                       AS avg_delivery_days
FROM order_facts f
JOIN order_items i ON i.order_id = f.order_id
WHERE f.counts_as_sale = 1
GROUP BY f.customer_state
ORDER BY freight_pct_of_price DESC, f.customer_state;
