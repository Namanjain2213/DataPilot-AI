
SELECT
    TO_CHAR(o.order_date, 'YYYY-MM') AS sales_month,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(
        oi.quantity * oi.unit_price *
        (1 - oi.discount_pct / 100)
    ) AS monthly_revenue
FROM orders o
JOIN order_items oi
    ON o.order_id = oi.order_id
WHERE o.status != 'Cancelled'
GROUP BY DATE_TRUNC('month', o.order_date),
         TO_CHAR(o.order_date, 'YYYY-MM')
ORDER BY DATE_TRUNC('month', o.order_date);
