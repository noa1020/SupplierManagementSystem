# Part 1 — Query results

## Order count and total amount per supplier (2026, excluding cancelled)

Source: `sql/queries/01_supplier_order_totals.sql`  
Parameters: `:period_start` = `2026-01-01`, `:period_end` = `2027-01-01`

| supplier_id | supplier_name | order_count | total_amount |
| --- | --- | --- | --- |
| 3 | Gamma Plastics | 3 | 40500 |
| 1 | Alpha Components | 3 | 35000 |
| 2 | Beta Logistics | 2 | 12000 |
| 4 | Delta Electronics | 2 | 5500 |
| 5 | Epsilon Labs | 0 | 0 |

## Suppliers with 2+ late orders (as of 2026-12-01)

Source: `sql/queries/02_suppliers_with_late_orders.sql`  
Parameters: `:as_of_date` = `2026-12-01`

| supplier_id | supplier_name | late_order_count | avg_days_late |
| --- | --- | --- | --- |
| 3 | Gamma Plastics | 3 | 7.0 |
| 1 | Alpha Components | 2 | 8.0 |
