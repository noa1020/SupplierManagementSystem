import re
from datetime import date
from typing import Any, Iterable, Mapping

from .models import Delivery, Rejection

# Strict YYYY-MM-DD. date.fromisoformat alone would also accept forms like "20260815".
_DATE_FORMAT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


class InvalidRecord(ValueError):
    """Raised with the reason a record can't be used."""


def parse_record(raw: Any) -> Delivery:
    if not isinstance(raw, Mapping):
        raise InvalidRecord("record is not an object")

    record_id = _text(raw.get("id"), "id")
    supplier = _text(raw.get("supplier"), "supplier")
    due = _date(raw.get("due"), "due")
    if due is None:
        raise InvalidRecord("missing due date")

    return Delivery(record_id, supplier, due, _date(raw.get("delivered"), "delivered"))


def clean(delivery_log: Iterable[Any]) -> tuple[list[Delivery], list[Rejection]]:
    """Returns the usable deliveries and the rejected records with their reasons.

    Records sharing an id are kept once if they describe the same delivery.
    If they disagree, there is no way to tell which one is right, so all of them are rejected.
    """
    rejected: list[tuple[int, Rejection]] = []
    by_id: dict[str, list[tuple[int, Any, Delivery]]] = {}

    for position, raw in enumerate(delivery_log):
        try:
            delivery = parse_record(raw)
        except InvalidRecord as error:
            rejected.append((position, Rejection(raw, str(error))))
            continue
        by_id.setdefault(delivery.id, []).append((position, raw, delivery))

    accepted: list[Delivery] = []
    for record_id, copies in by_id.items():
        first = copies[0][2]
        if all(delivery.same_facts_as(first) for _, _, delivery in copies):
            accepted.append(first)
            reason = f"duplicate of an earlier record with id {record_id}"
            rejected += [(position, Rejection(raw, reason)) for position, raw, _ in copies[1:]]
        else:
            reason = f"conflicting records with id {record_id}"
            rejected += [(position, Rejection(raw, reason)) for position, raw, _ in copies]

    rejected.sort(key=lambda item: item[0])
    return accepted, [rejection for _, rejection in rejected]


def _text(value: Any, field: str) -> str:
    """Required text, trimmed and with inner whitespace collapsed."""
    if value is not None and not isinstance(value, str):
        raise InvalidRecord(f"{field} must be text, got {value!r}")
    normalized = " ".join((value or "").split())
    if not normalized:
        raise InvalidRecord(f"missing {field}")
    return normalized


def _date(value: Any, field: str) -> date | None:
    if value is None:
        return None
    if isinstance(value, str) and _DATE_FORMAT.fullmatch(value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass  # right shape, impossible date such as 2026-06-31
    raise InvalidRecord(f"invalid {field} date {value!r}, expected YYYY-MM-DD")
