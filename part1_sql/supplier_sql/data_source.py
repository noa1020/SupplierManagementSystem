import json
from decimal import Decimal
from pathlib import Path
from typing import Any, Protocol

from .models import Dataset, Order, Supplier


class DataSource(Protocol):
    def read(self) -> Dataset: ...


class JsonDataSource:
    """Reads `suppliers` and `orders` from task_data.json."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def read(self) -> Dataset:
        raw = json.loads(self._path.read_text(encoding="utf-8"))
        return Dataset(
            suppliers=[self._to_supplier(item) for item in raw["suppliers"]],
            orders=[self._to_order(item) for item in raw["orders"]],
        )

    @staticmethod
    def _to_supplier(item: dict[str, Any]) -> Supplier:
        return Supplier(id=int(item["id"]), name=str(item["name"]).strip())

    @staticmethod
    def _to_order(item: dict[str, Any]) -> Order:
        return Order(
            id=int(item["id"]),
            supplier_id=int(item["supplier_id"]),
            amount=Decimal(str(item["amount"])),  # Decimal for money, not float
            status=str(item["status"]),
            order_date=item["order_date"],
            due_date=item["due_date"],
            delivered_date=item.get("delivered_date"),
        )
