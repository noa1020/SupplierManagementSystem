# Part 5 — Delivery report results

## On-time deliveries by supplier (lowest first)

| Supplier | Deliveries | On time | On time % |
| --- | ---: | ---: | ---: |
| Gamma Plastics | 3 | 1 | 33.3 |
| Alpha Components | 3 | 2 | 66.7 |
| Beta Logistics | 4 | 3 | 75.0 |

**Not delivered yet:** 1

## Rejected records (4)

| Id | Reason | Record |
| --- | --- | --- |
| D05 | duplicate of an earlier record with id D05 | `{"id": "D05", "supplier": "Beta Logistics", "due": "2026-06-18", "delivered": "2026-06-25"}` |
| D08 | invalid due date '2026-06-31', expected YYYY-MM-DD | `{"id": "D08", "supplier": "Gamma Plastics", "due": "2026-06-31", "delivered": "2026-07-02"}` |
| D10 | missing supplier | `{"id": "D10", "supplier": null, "due": "2026-07-21", "delivered": "2026-07-21"}` |
| D13 | invalid delivered date '15/08/2026', expected YYYY-MM-DD | `{"id": "D13", "supplier": "Beta Logistics", "due": "2026-08-15", "delivered": "15/08/2026"}` |
