-- Dates are stored as TEXT in 'YYYY-MM-DD' format.

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS suppliers;

CREATE TABLE suppliers (
    id   INTEGER PRIMARY KEY,
    name TEXT    NOT NULL UNIQUE
);

CREATE TABLE orders (
    id             INTEGER PRIMARY KEY,
    supplier_id    INTEGER NOT NULL REFERENCES suppliers (id),
    amount         NUMERIC NOT NULL CHECK (amount >= 0),
    status         TEXT    NOT NULL CHECK (status IN ('open', 'delivered', 'cancelled')),
    order_date     TEXT    NOT NULL CHECK (order_date = date(order_date)),
    due_date       TEXT    NOT NULL CHECK (due_date   = date(due_date)),
    delivered_date TEXT             CHECK (delivered_date IS NULL OR delivered_date = date(delivered_date)),

    CHECK (due_date >= order_date),
    CHECK (delivered_date IS NULL OR delivered_date >= order_date),
    CHECK ((status = 'delivered') = (delivered_date IS NOT NULL))
);

-- SQLite does not index foreign keys automatically.
CREATE INDEX idx_orders_supplier_id ON orders (supplier_id);
