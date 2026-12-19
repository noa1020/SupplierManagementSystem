-- Order count and total amount per supplier, for orders opened in 2026 that
-- were not cancelled. Includes suppliers with no orders.
-- Filters are in ON (not WHERE) so the LEFT JOIN keeps suppliers with no orders.

SELECT
    s.id                       AS supplier_id,
    s.name                     AS supplier_name,
    COUNT(o.id)                AS order_count,
    COALESCE(SUM(o.amount), 0) AS total_amount
FROM suppliers AS s
LEFT JOIN orders AS o
       ON  o.supplier_id = s.id
       AND o.status     <> 'cancelled'
       AND o.order_date >= :period_start   -- '2026-01-01'
       AND o.order_date <  :period_end     -- '2027-01-01'
GROUP BY s.id, s.name
ORDER BY total_amount DESC, s.name;
