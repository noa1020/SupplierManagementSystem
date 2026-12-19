from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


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
    delivered_date: Optional[str]


@dataclass(frozen=True)
class Dataset:
    suppliers: list[Supplier]
    orders: list[Order]
