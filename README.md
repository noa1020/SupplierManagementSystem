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

## Part 2 — REST API (C# / ASP.NET Core 8)

### How to run

Requires the .NET 8 SDK or newer.

```bash
cd part2_api
dotnet run --project src/SupplierOrders.Api --launch-profile http   # http://localhost:5080/swagger
dotnet test                                                         # run the tests
```

On startup the API creates an in-memory SQLite database and loads `suppliers` and `orders` from `task_data.json`. Restarting the API resets the data.

### Endpoints

**`GET /api/orders?status=open&supplier_id=1&page=1&page_size=20`**

All parameters are optional:

| Parameter | Allowed values | Default |
| --- | --- | --- |
| `status` | `open`, `delivered`, `cancelled` | no filter |
| `supplier_id` | a positive number | no filter |
| `page` | 1 or greater | 1 |
| `page_size` | 1–100 | 20 |

The response has `items` (each order includes `supplier_name`), plus `page`, `page_size`, `total_count` and `total_pages`. Orders are sorted by `id`.

**`POST /api/orders/{id}/deliver`** with body `{ "delivered_date": "2026-11-25" }`

| Case | Response |
| --- | --- |
| Order delivered | `200` with the updated order |
| Missing body, missing date, or a date not in `YYYY-MM-DD` | `400` |
| Delivery date before the order date | `400` |
| Order does not exist | `404` |
| Order is not `open` (delivered or cancelled), or was changed by a concurrent request | `409` |

Every error, including unknown routes (404) and wrong methods (405), returns `application/problem+json` (RFC 7807), with a readable message in `detail` or `errors`. Error tests check the status code, the format and the message.

### Structure

- `Controllers/OrdersController.cs`: HTTP only. It binds and validates input and maps results to status codes.
- `Services/OrderService.cs`: queries and updates orders through EF Core.
- `Domain/Order.cs`: the delivery rules, in `Order.Deliver()`.
- `Contracts/`: request and response types.
- `Infrastructure/`: the database context and loading of `task_data.json`.

### Decisions

- **No exceptions for expected failures.** `Deliver()` returns an `Error`, and the controller maps it: `NotFound` → 404, `Conflict` → 409, `Validation` → 400.
- **409 for a non-open order.** The request itself is valid; it conflicts with the order's current state.
- **Two simultaneous deliveries of the same order.** `status` is a concurrency token, so the second request gets `409` instead of silently overwriting the first.
- **`supplier_name` is fetched with a JOIN in the same query.** The list costs 2 SQL queries, a count and a page, whatever the page size, with no N+1.
- **`status` is checked against the three names.** If it were bound directly as an enum, ASP.NET would also accept numbers such as `status=1`.
- **Dates must be exactly `YYYY-MM-DD`.** A custom JSON converter rejects formats like `25/11/2026` and invalid dates like `2026-02-30`.
- **A delivery date later than "today" is allowed.** The task doesn't forbid it.
- **An unknown `supplier_id` returns an empty list,** not 404, because it is a filter.

### Tests

21 tests in `tests/SupplierOrders.Api.Tests`. They are end-to-end over HTTP with `WebApplicationFactory`, and each test gets its own fresh database:
- filtering by status and supplier, and paging
- invalid query parameters → 400, with the error on the right field
- a page beyond the last → empty `items`
- delivering an open order
- delivering a non-open order → 409
- a delivery date before the order date → 400
- an unknown order → 404
- a missing or malformed date, or a non-numeric id → 400
- an unknown route → 404 ProblemDetails
- two concurrent deliveries → only the first is saved

---

## AI usage

Parts 1–2 were written with Claude. I verified them by:
- calculating the expected results by hand
- writing a test for each rule
- checking the query plans with `EXPLAIN QUERY PLAN`
- calling the running API with `curl` and reading the actual responses

**Something I fixed:**
- **Part 1:** query 2 originally used `OR`. The query plan showed it did a full scan and ignored the indexes, so I rewrote it as `UNION ALL`.
- **Part 2:** all tests passed, but calling the API by hand showed two problems. `status=1` was accepted, and a bad date returned an unclear .NET error. I fixed both and added tests for them.

## What I would improve with another day

_(To be completed.)_
