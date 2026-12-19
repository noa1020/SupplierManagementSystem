import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from . import config


@dataclass(frozen=True)
class QueryDefinition:
    key: str
    title: str
    sql_file: Path
    params: Mapping[str, Any] = field(default_factory=dict)

    def sql(self) -> str:
        return self.sql_file.read_text(encoding="utf-8")


@dataclass(frozen=True)
class QueryResult:
    definition: QueryDefinition
    columns: list[str]
    rows: list[tuple[Any, ...]]


class QueryExecutor:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def run(self, definition: QueryDefinition) -> QueryResult:
        # Parameters are bound, never concatenated into the SQL.
        cursor = self._connection.execute(definition.sql(), dict(definition.params))
        columns = [column[0] for column in cursor.description]
        return QueryResult(definition=definition, columns=columns, rows=cursor.fetchall())


SUPPLIER_ORDER_TOTALS = QueryDefinition(
    key="supplier_order_totals",
    title="Order count and total amount per supplier (2026, excluding cancelled)",
    sql_file=config.QUERIES_DIR / "01_supplier_order_totals.sql",
    params={
        "period_start": config.REPORT_PERIOD_START,
        "period_end": config.REPORT_PERIOD_END,
    },
)

SUPPLIERS_WITH_LATE_ORDERS = QueryDefinition(
    key="suppliers_with_late_orders",
    title=f"Suppliers with 2+ late orders (as of {config.AS_OF_DATE})",
    sql_file=config.QUERIES_DIR / "02_suppliers_with_late_orders.sql",
    params={"as_of_date": config.AS_OF_DATE},
)

ALL_QUERIES = (SUPPLIER_ORDER_TOTALS, SUPPLIERS_WITH_LATE_ORDERS)
