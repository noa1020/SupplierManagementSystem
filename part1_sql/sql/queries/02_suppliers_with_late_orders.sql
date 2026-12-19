-- Suppliers with 2+ late orders: count and average days late.
-- Late = delivered after due date, or still open and due date has passed.
-- Cancelled orders are not counted.

WITH late_orders AS (
    -- delivered late
    SELECT supplier_id,
           julianday(delivered_date) - julianday(due_date) AS days_late
    FROM orders
    WHERE status = 'delivered'
      AND delivered_date > due_date

    UNION ALL

    -- open and overdue
    SELECT supplier_id,
           julianday(:as_of_date) - julianday(due_date) AS days_late
    FROM orders
    WHERE status = 'open'
      AND due_date < :as_of_date   -- '2026-12-01'
)
SELECT
    s.id                        AS supplier_id,
    s.name                      AS supplier_name,
    COUNT(*)                    AS late_order_count,
    ROUND(AVG(lo.days_late), 2) AS avg_days_late
FROM late_orders AS lo
JOIN suppliers   AS s ON s.id = lo.supplier_id
GROUP BY s.id, s.name
HAVING COUNT(*) >= 2
ORDER BY late_order_count DESC, avg_days_late DESC, s.name;
