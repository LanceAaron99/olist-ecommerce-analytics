-- =====================================================================
-- 02_build_order_facts.sql
-- One clean row per order, with every metric the analysis needs.
-- All later queries read from this view, so business rules live in ONE place.
--
-- Business rules
--   * Window: purchases from 2017-01-01 to 2018-08-31 (full months only)
--   * Late  : delivered to the customer AFTER the estimated delivery date
--   * Seller missed handover: seller gave the parcel to the carrier after
--     the shipping deadline Olist gave the seller (shipping_limit_date)
--   * Revenue (GMV) = item prices, excluding freight, for orders that were
--     not canceled / unavailable
-- =====================================================================

-- name: (build view)
CREATE OR REPLACE VIEW order_facts AS
WITH item_agg AS (
    SELECT order_id,
           COUNT(*)                  AS n_items,
           COUNT(DISTINCT seller_id) AS n_sellers,
           SUM(price)                AS item_value,
           SUM(freight_value)        AS freight_value,
           MAX(shipping_limit_date)  AS shipping_limit_date
    FROM order_items
    GROUP BY order_id
),
pay_agg AS (
    SELECT order_id,
           SUM(payment_value)        AS amount_paid,
           MAX(payment_installments) AS installments,
           MAX(CASE WHEN payment_sequential = 1 THEN payment_type END) AS main_payment_type
    FROM payments
    GROUP BY order_id
)
SELECT o.order_id,
       c.customer_unique_id,
       c.customer_state,
       o.order_status,
       o.order_purchase_timestamp,
       CAST(o.order_purchase_timestamp AS DATE)                         AS purchase_date,
       CAST(DATE_TRUNC('month', o.order_purchase_timestamp) AS DATE)    AS order_month,
       i.n_items,
       i.n_sellers,
       i.item_value,
       i.freight_value,
       p.amount_paid,
       p.installments,
       p.main_payment_type,
       r.review_score,
       CASE WHEN o.order_status IN ('canceled', 'unavailable') THEN 0 ELSE 1 END AS counts_as_sale,
       o.has_valid_delivery,
       CASE WHEN o.has_valid_delivery
            THEN CAST(o.order_delivered_customer_date AS DATE) - CAST(o.order_purchase_timestamp AS DATE)
       END AS delivery_days,
       CASE WHEN o.has_valid_delivery
            THEN CAST(o.order_delivered_customer_date AS DATE) - CAST(o.order_estimated_delivery_date AS DATE)
       END AS days_vs_estimate,                -- negative = early, positive = late
       CASE WHEN o.has_valid_delivery THEN
            CASE WHEN CAST(o.order_delivered_customer_date AS DATE)
                    > CAST(o.order_estimated_delivery_date AS DATE) THEN 1 ELSE 0 END
       END AS is_late,
       CASE WHEN o.order_delivered_carrier_date IS NOT NULL AND i.shipping_limit_date IS NOT NULL THEN
            CASE WHEN o.order_delivered_carrier_date > i.shipping_limit_date THEN 1 ELSE 0 END
       END AS seller_missed_handover
FROM orders o
JOIN customers   c ON c.customer_id = o.customer_id
LEFT JOIN item_agg i ON i.order_id = o.order_id
LEFT JOIN pay_agg  p ON p.order_id = o.order_id
LEFT JOIN reviews  r ON r.order_id = o.order_id
WHERE o.in_analysis_window;
