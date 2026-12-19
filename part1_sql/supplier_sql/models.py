from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Supplier:
    id: int
    name: str


@dataclass(frozen=True)
class Order:
    id: int
    supplier_id: int
    amount: Decimal
    status: str
    order_date: str
    due_date: str
    delivered_date: str | None


@dataclass(frozen=True)
class Dataset:
    suppliers: list[Supplier]
    orders: list[Order]
