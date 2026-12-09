-- =====================================================================
-- 01_data_validation.sql
-- Checks that the clean tables are safe to analyse.
-- Every check should return 0 problems (or an expected, documented number).
-- =====================================================================

-- name: row_counts
SELECT 'orders' AS table_name, COUNT(*) AS row_count FROM orders
UNION ALL SELECT 'order_items', COUNT(*) FROM order_items
UNION ALL SELECT 'payments',    COUNT(*) FROM payments
UNION ALL SELECT 'reviews',     COUNT(*) FROM reviews
UNION ALL SELECT 'customers',   COUNT(*) FROM customers
UNION ALL SELECT 'products',    COUNT(*) FROM products
UNION ALL SELECT 'sellers',     COUNT(*) FROM sellers;

-- name: integrity_checks
SELECT 'duplicate order_id in orders' AS check_name,
       COUNT(*) - COUNT(DISTINCT order_id) AS problems
FROM orders
UNION ALL
SELECT 'more than one review per order', COUNT(*) - COUNT(DISTINCT order_id) FROM reviews
UNION ALL
SELECT 'items with no matching order',
       COUNT(*) FROM order_items i WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.order_id = i.order_id)
UNION ALL
SELECT 'items with no matching product',
       COUNT(*) FROM order_items i WHERE NOT EXISTS (SELECT 1 FROM products p WHERE p.product_id = i.product_id)
UNION ALL
SELECT 'items with no matching seller',
       COUNT(*) FROM order_items i WHERE NOT EXISTS (SELECT 1 FROM sellers s WHERE s.seller_id = i.seller_id)
UNION ALL
SELECT 'orders with no matching customer',
       COUNT(*) FROM orders o WHERE NOT EXISTS (SELECT 1 FROM customers c WHERE c.customer_id = o.customer_id)
UNION ALL
SELECT 'items with price <= 0', COUNT(*) FROM order_items WHERE price <= 0
UNION ALL
SELECT 'delivered before purchase',
       COUNT(*) FROM orders WHERE order_delivered_customer_date < order_purchase_timestamp
UNION ALL
SELECT 'review score outside 1-5', COUNT(*) FROM reviews WHERE review_score NOT BETWEEN 1 AND 5;

-- name: payment_vs_item_totals
-- Payments should roughly equal items + freight. Small gaps come from vouchers/interest.
WITH item_tot AS (
    SELECT order_id, SUM(price + freight_value) AS item_total
    FROM order_items GROUP BY order_id
), pay_tot AS (
    SELECT order_id, SUM(payment_value) AS paid FROM payments GROUP BY order_id
)
SELECT COUNT(*)                                                    AS orders_compared,
       SUM(CASE WHEN ABS(p.paid - i.item_total) <= 1 THEN 1 ELSE 0 END) AS within_1_brl,
       ROUND(100.0 * SUM(CASE WHEN ABS(p.paid - i.item_total) <= 1 THEN 1 ELSE 0 END) / COUNT(*), 1)
                                                                   AS pct_within_1_brl
FROM item_tot i
JOIN pay_tot p USING (order_id);

-- name: missing_values_orders
SELECT COUNT(*)                                                         AS total_orders,
       SUM(CASE WHEN order_approved_at IS NULL THEN 1 ELSE 0 END)             AS missing_approved,
       SUM(CASE WHEN order_delivered_carrier_date IS NULL THEN 1 ELSE 0 END)  AS missing_carrier_date,
       SUM(CASE WHEN order_delivered_customer_date IS NULL THEN 1 ELSE 0 END) AS missing_delivered_date,
       SUM(CASE WHEN has_valid_delivery THEN 1 ELSE 0 END)                    AS valid_deliveries
FROM orders;
