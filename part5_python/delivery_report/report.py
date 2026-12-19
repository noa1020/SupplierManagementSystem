from collections import Counter
from typing import Any, Iterable

from .models import Delivery, DeliveryReport, SupplierStats
from .validation import clean


def build_delivery_report(delivery_log: Iterable[Any]) -> DeliveryReport:
    deliveries, rejected = clean(delivery_log)
    delivered = [d for d in deliveries if not d.is_pending]
    return DeliveryReport(
        suppliers=_supplier_stats(delivered),
        pending=len(deliveries) - len(delivered),
        rejected=rejected,
    )


def _supplier_stats(delivered: list[Delivery]) -> list[SupplierStats]:
    groups: dict[str, list[Delivery]] = {}
    for delivery in delivered:
        groups.setdefault(delivery.supplier_key, []).append(delivery)

    stats = [
        SupplierStats(
            supplier=_display_name(group),
            deliveries=len(group),
            on_time=sum(d.on_time for d in group),
        )
        for group in groups.values()
    ]
    return sorted(stats, key=lambda s: (s.on_time_rate, s.supplier.casefold()))


def _display_name(group: list[Delivery]) -> str:
    """The most common spelling; on a tie, the one seen first."""
    return Counter(d.supplier for d in group).most_common(1)[0][0]
