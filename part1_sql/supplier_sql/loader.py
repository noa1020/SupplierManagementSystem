import sqlite3

from .models import Dataset


class SqliteDataLoader:
    """Inserts all data in one transaction: if any row is invalid, nothing is saved."""

    _INSERT_SUPPLIER = "INSERT INTO suppliers (id, name) VALUES (:id, :name)"
    _INSERT_ORDER = """
        INSERT INTO orders
            (id, supplier_id, amount, status, order_date, due_date, delivered_date)
        VALUES
            (:id, :supplier_id, :amount, :status, :order_date, :due_date, :delivered_date)
    """

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def load(self, dataset: Dataset) -> None:
        with self._connection:  # commit on success, rollback on error
            self._connection.executemany(
                self._INSERT_SUPPLIER,
                ({"id": s.id, "name": s.name} for s in dataset.suppliers),
            )
            self._connection.executemany(
                self._INSERT_ORDER,
                (
                    {
                        "id": o.id,
                        "supplier_id": o.supplier_id,
                        "amount": str(o.amount),  # sqlite3 can't bind Decimal
                        "status": o.status,
                        "order_date": o.order_date,
                        "due_date": o.due_date,
                        "delivered_date": o.delivered_date,
                    }
                    for o in dataset.orders
                ),
            )
