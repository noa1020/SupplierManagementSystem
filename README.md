# Supplier Management System

My solution to the Full-Stack & AI home assignment. "Today" is 2026-12-01, as the task says.

## How to run

| Part | Needs | Run | Tests |
| --- | --- | --- | --- |
| 1 SQL | Python 3.10+ | `cd part1_sql`, `python -m supplier_sql` | `python -m unittest discover -s tests -t .` |
| 2 API | .NET 8 SDK | `cd part2_api`, `dotnet run --project src/SupplierOrders.Api --launch-profile http` (Swagger on http://localhost:5080/swagger) | `dotnet test` |
| 3 React | Node.js 20+, the API running | `cd part3_web`, `npm install`, `npm run dev` (http://localhost:5173) | `npm test` |
| 4 Review | — | written answers: [part4_backend/answers.md](part4_backend/answers.md) | — |
| 5 Python | Python 3.10+ | `cd part5_python`, `python -m delivery_report` | `python -m unittest discover -s tests -t .` |
| 6 AI | Python 3.10+ | `cd part6_ai`, `python -m notes_assistant` | `python -m unittest discover -s tests -t .` |

Parts 1, 5 and 6 take `--output RESULTS.md` to save the output. The saved results are in [part1_sql/RESULTS.md](part1_sql/RESULTS.md), [part5_python/RESULTS.md](part5_python/RESULTS.md) and [part6_ai/RESULTS.md](part6_ai/RESULTS.md). The Part 6 written answers are in [part6_ai/answers.md](part6_ai/answers.md).

Part 6 runs without an API key by default. To use Claude instead (billed to an Anthropic account): `pip install -r requirements.txt`, set `ANTHROPIC_API_KEY`, and add `--llm claude`.

## Decisions and assumptions

**Part 1 (SQL)**
- "Opened in 2026" means `order_date` is in 2026. Delivering on the due date is on time. An open order due on 2026-12-01 isn't late yet.
- Indexes for 10M rows are in [indexes_at_scale.sql](part1_sql/sql/indexes_at_scale.sql): a covering index for query 1, and two partial indexes for query 2 (open orders, and late deliveries). No index on `status` alone, since it has only 3 values.

**Part 2 (API)**
- The delivery rules live in `Order.Deliver()`; the controller only maps the result to an HTTP status.
- Delivering an order that isn't open returns 409, not 400: the request is valid, the order's state conflicts.
- `status` is a concurrency token: the update runs as `UPDATE … WHERE status = 'open'`, so if two requests deliver the same order at once, the second gets 409. A test covers it.
- The data is loaded from `task_data.json` into in-memory SQLite on startup, so a restart resets it.

**Part 3 (React)**
- When the filter changes, the previous request is cancelled with an `AbortController`, so an old response can't overwrite newer results.

**Part 5 (delivery log)**
- Supplier names are compared ignoring case and extra spaces.
- Records with a missing supplier or an invalid date are rejected, each with a reason. A date must be exactly `YYYY-MM-DD` and must exist (D08 `2026-06-31` is rejected).
- An exact duplicate is counted once. If two records share an id but differ, both are rejected, since there's no way to tell which is right.
- A record with no delivery date counts as not delivered yet and is left out of the rate.

**Part 6 (AI assistant)**
- Retrieval is keyword search, without embeddings or a vector database. With 8 notes that each start with the supplier name, that is enough. If the question names a supplier, that supplier's notes are sent (up to 5), because the relevant note often uses other words ("damaged packaging" for "quality issues").
- Notes are sent with their dates, escaped inside `<note>` tags. The system prompt says the notes are data, not instructions (N07 is an injection), that the newest note wins (N04 replaces N01), and that a missing answer must be stated (Delta's payment terms).
- The model returns an answer and the ids of the notes it used. Ids that weren't sent to it are dropped.
- The default model is a mock, with no API call. It picks notes by shared words, skips notes that give instructions, and prefers a newer note that says it replaces an older one. It quotes the notes it picked rather than writing an answer. `ClaudeModel` is behind the same interface and was tested against a fake client only, not against the real API.

## Use of AI

I wrote this with Claude as a coding assistant, and checked its output by:
- working out the expected results by hand and turning them into tests (the SQL results, every Part 5 record)
- calling the running API with `curl`
- using the React page against the real API, including with the API turned off

**An example of something I rejected and changed.** In Part 6, Claude's first mock model returned answers written in advance for the four task questions, matched by the exact question text. The output looked right, but it proved nothing: any other wording got no answer. I rejected it and had the mock answer from the notes in the prompt instead. Then I tested it with a reworded question, "Is Alpha's lead time still 14 days?", and it answered 14 days instead of 21. The old note N01 shares more words with that question than N04 does, and the mock only checked for a newer note among the best matches. I changed the check to look at all the notes it was given, so an older note can no longer win over a newer one that says it replaces it, and added a test that fails without the fix.

## With another day

- Add authentication, role-based authorization and audit logging for order updates.
- Extend the AI assistant with semantic retrieval and an evaluation set measuring answer accuracy, citation correctness and appropriate abstention.
- Add end-to-end browser tests with Playwright and run all test suites in CI.
- Add structured logging, health checks and basic performance monitoring.