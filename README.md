# Supplier Management System

Solution to the *Full-Stack & AI* home assignment.

All date calculations use **2026-12-01** as "today", as the task specifies.

---

## Part 1 — SQL

### How to run

Requires Python 3.10+ and nothing else (standard library only). By default the script reads `task_data.json` from the repository root.

```bash
cd part1_sql
python -m supplier_sql                          # load the data, run both queries, print the results
python -m supplier_sql --data path/to/file.json # use a different data file
python -m supplier_sql --output RESULTS.md      # also save the results to a file
python -m unittest discover -s tests -t . -v    # run the tests
```

### Files

- [`sql/schema.sql`](part1_sql/sql/schema.sql): the tables and constraints.
- [`sql/queries/`](part1_sql/sql/queries/): the two queries.
- [`supplier_sql/`](part1_sql/supplier_sql/): Python code that loads the JSON into SQLite and runs the queries.
- [`tests/`](part1_sql/tests/): the tests.
- [`RESULTS.md`](part1_sql/RESULTS.md): the query results.

### Assumptions

- Query 1: "opened in 2026" is decided by `order_date`, not by the due or delivery date.
- Delivered on the due date counts as on time.
- An open order due exactly on 2026-12-01 is not late yet.
- Days late for an open, overdue order = 2026-12-01 minus the due date.

### Indexes for 10M rows

The index definitions are in [`sql/indexes_at_scale.sql`](part1_sql/sql/indexes_at_scale.sql).

- **Query 1:** `(supplier_id, order_date, status, amount)`. The index starts with the join column and then the date range. It also holds `status` and `amount`, so the query is answered from the index without reading the table.
- **Query 2, open overdue orders:** `(due_date, supplier_id) WHERE status = 'open'`. This partial index contains only open orders, so it stays small.
- **Query 2, delivered late:** `(supplier_id, due_date, delivered_date) WHERE status = 'delivered' AND delivered_date > due_date`. A regular index cannot filter by comparing two columns. A partial index stores only the late rows.
- **Not indexed:** `status` alone. It has only 3 values, so an index on it doesn't help.

I measured this with a one-off script (not included) on 200k randomly generated orders. Query 1 went from 117 ms to 7 ms, and Query 2 from 88 ms to 33 ms.

To check that the indexes are used:

1. Create a database file with the indexes:
   ```bash
   cd part1_sql
   python -m supplier_sql --db suppliers.db --with-scale-indexes
   ```
2. Open `suppliers.db` in any SQLite client (for example, the `sqlite3` command line or DB Browser for SQLite).
3. Run `EXPLAIN QUERY PLAN` followed by the query.
4. The plan should name the new indexes, for example `USING COVERING INDEX idx_orders_supplier_orderdate_cover`.

Timings are only meaningful on a large table. The sample data has just 12 orders.

### Tests

11 tests:
- Both queries against `task_data.json`, with expected results I calculated by hand.
- Edge cases:
  - a supplier with no orders
  - cancelled orders and orders outside 2026
  - an order due exactly on 2026-12-01
  - a supplier with only one late order
- Schema checks: invalid rows are rejected.

---

## AI usage

Part 1 was written with Claude. I verified it by:
- calculating the expected results by hand
- writing a test for each rule
- checking the query plans with `EXPLAIN QUERY PLAN`

**Something I fixed:** query 2 originally used `OR`. The query plan showed it did a full scan and ignored the indexes, so I rewrote it as `UNION ALL`.

## What I would improve with another day

_(To be completed.)_
