-- =====================================================================
-- 08_payments.sql  -  How do customers pay? (finance angle)
-- =====================================================================

-- name: payment_mix
SELECT p.payment_type,
       COUNT(DISTINCT p.order_id)                                   AS orders,
       ROUND(SUM(p.payment_value), 0)                               AS value_brl,
       ROUND(100.0 * SUM(p.payment_value) / SUM(SUM(p.payment_value)) OVER (), 1) AS pct_of_value,
       ROUND(AVG(p.payment_value), 2)                               AS avg_payment_brl
FROM payments p
JOIN order_facts f ON f.order_id = p.order_id
GROUP BY p.payment_type
ORDER BY value_brl DESC;

-- name: installments_by_order_value
-- Bigger baskets are paid over more months: Olist effectively finances demand.
SELECT CASE WHEN amount_paid <  50  THEN '1. < 50'
            WHEN amount_paid < 100  THEN '2. 50-99'
            WHEN amount_paid < 200  THEN '3. 100-199'
            WHEN amount_paid < 500  THEN '4. 200-499'
            ELSE                         '5. 500+' END       AS order_value_brl,
       COUNT(*)                                              AS card_orders,
       ROUND(AVG(installments), 1)                           AS avg_installments,
       ROUND(100.0 * AVG(CASE WHEN installments >= 6 THEN 1 ELSE 0 END), 1) AS pct_6plus_installments
FROM order_facts
WHERE main_payment_type = 'credit_card'
GROUP BY 1
ORDER BY 1;
