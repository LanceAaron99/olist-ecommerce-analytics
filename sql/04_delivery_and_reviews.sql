-- =====================================================================
-- 04_delivery_and_reviews.sql  -  What drives bad reviews?
-- =====================================================================

-- name: review_by_delivery_timing
-- Bucket each delivered order by how early/late it arrived vs the promise.
SELECT CASE WHEN days_vs_estimate <= -10 THEN '1. 10+ days early'
            WHEN days_vs_estimate <=  -1 THEN '2. 1-9 days early'
            WHEN days_vs_estimate  =   0 THEN '3. On the day'
            WHEN days_vs_estimate <=   3 THEN '4. 1-3 days late'
            WHEN days_vs_estimate <=   7 THEN '5. 4-7 days late'
            ELSE                              '6. 8+ days late' END       AS delivery_timing,
       COUNT(*)                                                          AS orders,
       ROUND(AVG(review_score), 2)                                       AS avg_review,
       ROUND(100.0 * AVG(CASE WHEN review_score <= 2 THEN 1 ELSE 0 END), 1) AS pct_1_2_star
FROM order_facts
WHERE has_valid_delivery AND review_score IS NOT NULL
GROUP BY 1
ORDER BY 1;

-- name: late_vs_on_time
SELECT CASE WHEN is_late = 1 THEN 'Late' ELSE 'On time' END              AS delivery,
       COUNT(*)                                                          AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)                AS pct_of_orders,
       ROUND(AVG(review_score), 2)                                       AS avg_review,
       SUM(CASE WHEN review_score <= 2 THEN 1 ELSE 0 END)                AS bad_reviews,
       ROUND(100.0 * SUM(CASE WHEN review_score <= 2 THEN 1 ELSE 0 END)
             / SUM(SUM(CASE WHEN review_score <= 2 THEN 1 ELSE 0 END)) OVER (), 1)
                                                                         AS pct_of_all_bad_reviews
FROM order_facts
WHERE has_valid_delivery AND review_score IS NOT NULL
GROUP BY 1;

-- name: late_rate_by_month
SELECT order_month,
       COUNT(*)                              AS delivered_orders,
       SUM(is_late)                          AS late_orders,
       ROUND(100.0 * AVG(is_late), 1)        AS late_pct,
       ROUND(AVG(delivery_days), 1)          AS avg_delivery_days
FROM order_facts
WHERE has_valid_delivery
GROUP BY order_month
ORDER BY order_month;

-- name: late_rate_by_state
-- Rank by NUMBER of late orders (business impact), not just the rate.
SELECT customer_state,
       COUNT(*)                                          AS delivered_orders,
       SUM(is_late)                                      AS late_orders,
       ROUND(100.0 * AVG(is_late), 1)                    AS late_pct,
       ROUND(AVG(delivery_days), 1)                      AS avg_delivery_days,
       ROUND(AVG(review_score), 2)                       AS avg_review,
       RANK() OVER (ORDER BY SUM(is_late) DESC)          AS rank_by_late_orders,
       ROUND(100.0 * SUM(SUM(is_late)) OVER (ORDER BY SUM(is_late) DESC)
             / SUM(SUM(is_late)) OVER (), 1)             AS cumulative_pct_of_late
FROM order_facts
WHERE has_valid_delivery
GROUP BY customer_state
ORDER BY late_orders DESC;

-- name: late_root_cause
-- Did the seller hand over late, or did the carrier lose time after pickup?
SELECT CASE WHEN seller_missed_handover = 1 THEN 'Seller handed over late'
            ELSE 'Seller on time (delay in transit)' END   AS cause,
       COUNT(*)                                            AS late_orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)  AS pct_of_late_orders
FROM order_facts
WHERE is_late = 1 AND seller_missed_handover IS NOT NULL
GROUP BY 1;

-- name: handover_effect_on_lateness
SELECT CASE WHEN seller_missed_handover = 1 THEN 'Missed handover' ELSE 'On-time handover' END AS seller_handover,
       COUNT(*)                         AS orders,
       ROUND(100.0 * AVG(is_late), 1)   AS late_pct,
       ROUND(AVG(review_score), 2)      AS avg_review
FROM order_facts
WHERE has_valid_delivery AND seller_missed_handover IS NOT NULL
GROUP BY 1;
