# Supplier Management System

My solution to the Full-Stack & AI home assignment.

Throughout, "today" is **2026-12-01**, as the task says.

## Part 1 — SQL

Python 3.10+, standard library only.

```bash
cd part1_sql
python -m supplier_sql                         # load task_data.json into SQLite and print both query results
python -m unittest discover -s tests -t . -v   # tests
```

The queries are in [`sql/queries/`](part1_sql/sql/queries/) and the results are in [`RESULTS.md`](part1_sql/RESULTS.md).

**Assumptions**
- "Opened in 2026" means `order_date` is in 2026.
- Delivering on the due date counts as on time.
- An open order due exactly on 2026-12-01 isn't late yet.
- For an open late order, days late = 2026-12-01 minus the due date.

**Indexes for 10M rows** (DDL in [`indexes_at_scale.sql`](part1_sql/sql/indexes_at_scale.sql))
- `(supplier_id, order_date, status, amount)` for query 1. It starts with the join column, then the date range, and covers the columns the query reads, so the table itself is never touched.
- `(due_date, supplier_id) WHERE status = 'open'` for open overdue orders. It's a partial index and stays small, because most orders are history.
- `(supplier_id, due_date, delivered_date) WHERE status = 'delivered' AND delivered_date > due_date` for late deliveries. A regular index can't filter on one column compared to another, but a partial index can.
- I wouldn't index `status` on its own: with only 3 values it doesn't narrow anything down.

I checked this on 200k generated orders with a throwaway script. Query 1 went from 117 ms to 7 ms, and query 2 from 88 ms to 33 ms. To see the plans yourself, run `python -m supplier_sql --db suppliers.db --with-scale-indexes`, open the file in any SQLite client and run `EXPLAIN QUERY PLAN` on a query.

## Part 2 — REST API (ASP.NET Core 8)

.NET 8 SDK or newer.

```bash
cd part2_api
dotnet run --project src/SupplierOrders.Api --launch-profile http   # http://localhost:5080/swagger
dotnet test
```

On startup the API loads `task_data.json` into an in-memory SQLite database, so a restart resets the data.

- `GET /api/orders` takes optional `status`, `supplier_id`, `page` (default 1) and `page_size` (default 20, max 100).
- `POST /api/orders/{id}/deliver` takes the body `{ "delivered_date": "YYYY-MM-DD" }`.

Every error is returned as ProblemDetails, with a message that names the field:
- `400` for invalid input, or a delivery date before the order date
- `404` for an unknown order
- `409` when the order isn't open

**Decisions**
- The delivery rules live in `Order.Deliver()`. The controller only translates the result into an HTTP status.
- A non-open order returns 409, not 400. The request is fine; the order's state is what conflicts.
- `status` is a concurrency token. If two requests deliver the same order at once, the second gets 409 instead of overwriting the first.
- The supplier name comes from a JOIN, so the list always costs 2 queries, with no N+1.
- `status` is bound as a string. As an enum, ASP.NET would also accept `status=1`.
- A delivery date in the future is allowed, since the task doesn't forbid it.

21 integration tests run over HTTP, each against its own fresh database.

## Part 3 — React

Node.js 20+. Start the API from Part 2 first.

```bash
cd part3_web
npm install
npm run dev    # http://localhost:5173
npm test
```

One screen: a table of orders, a status filter and paging. It handles loading, errors (with a Retry button) and empty results. The Vite dev server proxies `/api` to the API, so no CORS setup is needed.

When the filter changes, the previous request is cancelled and its late response is ignored, so it can't overwrite the newer results.

## Part 4 — Code review and incident

The answers are in [`part4_backend/answers.md`](part4_backend/answers.md).

## Part 5 — Python

Python 3.10+, standard library only.

```bash
cd part5_python
python -m delivery_report                      # print the report for the delivery_log in task_data.json
python -m delivery_report --output RESULTS.md  # also save it as Markdown
python -m unittest discover -s tests -t . -v   # tests
```

`build_delivery_report(delivery_log)` returns the per-supplier stats (lowest on-time rate first), the number of records not delivered yet, and the rejected records with a reason for each. Validation is in [`validation.py`](part5_python/delivery_report/validation.py) and the calculation in [`report.py`](part5_python/delivery_report/report.py). The results are in [`RESULTS.md`](part5_python/RESULTS.md).

**Data problems and what I did with each**

| Problem in the log | Example | Decision |
| --- | --- | --- |
| Supplier name differs in case or spaces | `alpha components `, `BETA LOGISTICS` | Same supplier. Names are trimmed and compared case-insensitively; the report shows the most common spelling. |
| Missing supplier | D10 | Rejected. The delivery can't be attributed to anyone. |
| Date not in `YYYY-MM-DD` | D13 `15/08/2026` | Rejected, as the task requires. The check is strict: `2026-8-15` or `20260815` are rejected too. |
| Date in the right format that doesn't exist | D08 `2026-06-31` | Rejected. |
| Exact duplicate | D05 twice | Counted once; the copy is listed as rejected. |
| Same id, different content | — | All copies are rejected, because there's no way to know which is right. |
| No delivery date | D12 | Not delivered yet: counted in "not delivered yet" and left out of the rate. Its other fields are still validated. |

**Other assumptions**
- Delivering on the due date counts as on time, as the task says.
- A record with several problems is rejected for the first one found.
- A supplier whose records are all undelivered has no rate, so it isn't listed.
- The percentage is rounded to one decimal; sorting uses the exact rate, then the name.

16 tests: the provided data checked record by record, plus the on-time boundary, pending records, name variants, every invalid date form, and duplicates.

## Use of AI

I wrote this with Claude as a coding assistant. To check its output I:
- worked out the expected query results by hand and turned them into tests
- looked at the query plans
- called the running API with `curl`
- opened the React page against the real API, including with the API turned off
- classified each `delivery_log` record by hand and turned that into the Part 5 acceptance test

Things that checking caught and that I fixed:
- **Query 2** first used `WHERE … OR …`. The query plan showed it ignored the indexes, so I split it into a `UNION ALL`.
- **The API** passed all its tests but still accepted `status=1`, and returned an unreadable .NET error for a bad date. I found both by calling it by hand, then added tests.
- **The React page** could show stale results if an old request finished after a newer one. I wrote a failing test first, then fixed it.
- With the API down, **the page** said "HTTP 502" instead of a clear message, because the dev proxy returns 502 rather than a network error. My mocked tests hadn't caught this.

## With another day

- A file-based database with migrations, instead of reloading the JSON on every start.
- A browser test (Playwright) that runs the React page against the real API.
- A CI pipeline that runs all three test suites.
