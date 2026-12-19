-- Proposed indexes for 10M orders (see README). Not applied by default;
-- run with: python -m supplier_sql --with-scale-indexes

-- Query 1: covers the join, the date range and the selected columns.
CREATE INDEX IF NOT EXISTS idx_orders_supplier_orderdate_cover
    ON orders (supplier_id, order_date, status, amount);

-- Query 2: open orders only.
CREATE INDEX IF NOT EXISTS idx_orders_open_due
    ON orders (due_date, supplier_id)
    WHERE status = 'open';

-- Query 2: late deliveries only.
CREATE INDEX IF NOT EXISTS idx_orders_delivered_late
    ON orders (supplier_id, due_date, delivered_date)
    WHERE status = 'delivered' AND delivered_date > due_date;

ANALYZE;
