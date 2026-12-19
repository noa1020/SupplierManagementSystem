from dataclasses import dataclass
from datetime import date
from typing import Any, Mapping


@dataclass(frozen=True)
class Delivery:
    """A log record that passed validation."""

    id: str
    supplier: str  # trimmed, inner whitespace collapsed, original casing
    due: date
    delivered: date | None

    @property
    def supplier_key(self) -> str:
        """Groups spellings that differ only in case."""
        return self.supplier.casefold()

    @property
    def is_pending(self) -> bool:
        return self.delivered is None

    @property
    def on_time(self) -> bool:
        return self.delivered is not None and self.delivered <= self.due

    def same_facts_as(self, other: "Delivery") -> bool:
        return (self.supplier_key, self.due, self.delivered) == (
            other.supplier_key, other.due, other.delivered)


@dataclass(frozen=True)
class Rejection:
    record: Any  # the raw record, as it appeared in the log
    reason: str

    @property
    def record_id(self) -> Any:
        return self.record.get("id") if isinstance(self.record, Mapping) else None


@dataclass(frozen=True)
class SupplierStats:
    supplier: str
    deliveries: int
    on_time: int

    @property
    def on_time_rate(self) -> float:
        return self.on_time / self.deliveries

    @property
    def on_time_percent(self) -> float:
        return round(100 * self.on_time_rate, 1)


@dataclass(frozen=True)
class DeliveryReport:
    suppliers: list[SupplierStats]  # lowest on-time rate first
    pending: int
    rejected: list[Rejection]  # in log order
