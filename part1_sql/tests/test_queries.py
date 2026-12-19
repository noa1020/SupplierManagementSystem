"""Tests for the Part 1 schema and queries."""

import sqlite3
import unittest
from decimal import Decimal

from supplier_sql import config
from supplier_sql.data_source import JsonDataSource
from supplier_sql.database import execute_script
from supplier_sql.loader import SqliteDataLoader
from supplier_sql.models import Dataset, Order, Supplier
from supplier_sql.queries import (
    SUPPLIER_ORDER_TOTALS,
    SUPPLIERS_WITH_LATE_ORDERS,
    QueryExecutor,
)


def make_connection(dataset: Dataset) -> sqlite3.Connection:
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON;")
    execute_script(connection, config.SCHEMA_FILE)
    SqliteDataLoader(connection).load(dataset)
    return connection


def order(id_: int, supplier_id: int, status: str, order_date: str, due_date: str,
          delivered_date: str | None = None, amount: int = 100) -> Order:
    return Order(id_, supplier_id, Decimal(amount), status, order_date, due_date, delivered_date)


class _DbTestCase(unittest.TestCase):
    def use(self, dataset: Dataset) -> QueryExecutor:
        connection = make_connection(dataset)
        self.addCleanup(connection.close)
        return QueryExecutor(connection)


class AcceptanceTests(_DbTestCase):
    """Run both queries against the provided task_data.json."""

    def setUp(self) -> None:
        self.executor = self.use(JsonDataSource(config.DEFAULT_DATA_FILE).read())

    def test_supplier_order_totals(self) -> None:
        rows = self.executor.run(SUPPLIER_ORDER_TOTALS).rows
        self.assertEqual(
            rows,
            [
                (3, "Gamma Plastics", 3, 40500),
                (1, "Alpha Components", 3, 35000),
                (2, "Beta Logistics", 2, 12000),
                (4, "Delta Electronics", 2, 5500),
                (5, "Epsilon Labs", 0, 0),
            ],
        )

    def test_suppliers_with_late_orders(self) -> None:
        rows = self.executor.run(SUPPLIERS_WITH_LATE_ORDERS).rows
        self.assertEqual(
            rows,
            [
                (3, "Gamma Plastics", 3, 7.0),    # 107:+10, 108:+4, 109(open):+7
                (1, "Alpha Components", 2, 8.0),  # 102:+5,  103(open):+11
            ],
        )


class SupplierOrderTotalsRules(_DbTestCase):

    def test_supplier_without_orders_is_listed_with_zeros(self) -> None:
        executor = self.use(Dataset([Supplier(1, "Lonely")], []))
        self.assertEqual(executor.run(SUPPLIER_ORDER_TOTALS).rows, [(1, "Lonely", 0, 0)])

    def test_cancelled_and_out_of_period_orders_are_excluded(self) -> None:
        executor = self.use(Dataset(
            [Supplier(1, "S")],
            [
                order(1, 1, "open",      "2026-03-01", "2026-03-10", amount=10),
                order(2, 1, "cancelled", "2026-03-01", "2026-03-10", amount=1000),
                order(3, 1, "delivered", "2025-12-31", "2026-01-10", "2026-01-05", amount=1000),
                order(4, 1, "open",      "2027-01-01", "2027-01-10", amount=1000),
                order(5, 1, "delivered", "2026-12-31", "2027-01-10", "2027-01-02", amount=5),
            ],
        ))
        # Only orders 1 and 5 (boundary dates 2026-12-31 included, 2027-01-01 not).
        self.assertEqual(executor.run(SUPPLIER_ORDER_TOTALS).rows, [(1, "S", 2, 15)])

    def test_supplier_with_only_cancelled_orders_still_appears(self) -> None:
        # Guards against moving the status filter from ON to WHERE.
        executor = self.use(Dataset(
            [Supplier(1, "S")],
            [order(1, 1, "cancelled", "2026-03-01", "2026-03-10")],
        ))
        self.assertEqual(executor.run(SUPPLIER_ORDER_TOTALS).rows, [(1, "S", 0, 0)])


class LateOrdersRules(_DbTestCase):
    AS_OF = config.AS_OF_DATE  # 2026-12-01

    def _late_rows(self, orders: list[Order]):
        executor = self.use(Dataset([Supplier(1, "S")], orders))
        return executor.run(SUPPLIERS_WITH_LATE_ORDERS).rows

    def test_delivered_late_and_open_overdue_both_count(self) -> None:
        rows = self._late_rows([
            order(1, 1, "delivered", "2026-10-01", "2026-10-10", "2026-10-13"),  # +3
            order(2, 1, "open",      "2026-11-01", "2026-11-21"),                # +10
        ])
        self.assertEqual(rows, [(1, "S", 2, 6.5)])

    def test_single_late_order_is_below_threshold(self) -> None:
        rows = self._late_rows([
            order(1, 1, "delivered", "2026-10-01", "2026-10-10", "2026-10-13"),
        ])
        self.assertEqual(rows, [])

    def test_on_time_cancelled_and_not_yet_due_are_not_late(self) -> None:
        rows = self._late_rows([
            order(1, 1, "delivered", "2026-10-01", "2026-10-10", "2026-10-10"),  # on due date
            order(2, 1, "cancelled", "2026-10-01", "2026-10-10"),                # cancelled
            order(3, 1, "open",      "2026-11-20", self.AS_OF),                  # due today
            order(4, 1, "open",      "2026-11-20", "2026-12-15"),                # due in future
        ])
        self.assertEqual(rows, [])


class SchemaConstraints(_DbTestCase):

    def test_invalid_rows_are_rejected_and_load_is_atomic(self) -> None:
        connection = make_connection(Dataset([Supplier(1, "S")], []))
        self.addCleanup(connection.close)
        bad = Dataset(
            [Supplier(2, "T")],
            [order(1, 1, "shipped", "2026-01-01", "2026-01-10")],  # invalid status
        )
        with self.assertRaises(sqlite3.IntegrityError):
            SqliteDataLoader(connection).load(bad)
        # Supplier 2 must have been rolled back together with the bad order.
        count = connection.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0]
        self.assertEqual(count, 1)

    def test_delivered_before_order_date_is_rejected(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            make_connection(Dataset(
                [Supplier(1, "S")],
                [order(1, 1, "delivered", "2026-05-10", "2026-05-20", "2026-05-01")],
            ))

    def test_unknown_supplier_is_rejected(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            make_connection(Dataset([], [order(1, 99, "open", "2026-01-01", "2026-01-10")]))


if __name__ == "__main__":
    unittest.main()
