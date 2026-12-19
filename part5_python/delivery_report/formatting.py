import json

from .models import DeliveryReport


def format_markdown(report: DeliveryReport) -> str:
    lines = [
        "## On-time deliveries by supplier (lowest first)",
        "",
        "| Supplier | Deliveries | On time | On time % |",
        "| --- | ---: | ---: | ---: |",
        *(f"| {s.supplier} | {s.deliveries} | {s.on_time} | {s.on_time_percent} |"
          for s in report.suppliers),
        "",
        f"**Not delivered yet:** {report.pending}",
        "",
        f"## Rejected records ({len(report.rejected)})",
        "",
        "| Id | Reason | Record |",
        "| --- | --- | --- |",
        *(f"| {r.record_id or '—'} | {r.reason} | `{json.dumps(r.record, ensure_ascii=False)}` |"
          for r in report.rejected),
    ]
    return "\n".join(lines) + "\n"
