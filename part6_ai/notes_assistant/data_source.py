import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from .models import Note

DEFAULT_DATA_FILE = Path(__file__).resolve().parents[2] / "task_data.json"

# Notes start with the supplier name: "Gamma Plastics: injection molding machine broke down..."
_SUPPLIER_PREFIX = re.compile(r"^\s*([^:\n]{1,80}?)\s*:\s")


def load_notes(path: Path = DEFAULT_DATA_FILE) -> list[Note]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [to_note(item) for item in raw["supplier_notes"]]


def to_note(item: dict[str, Any]) -> Note:
    text = str(item["text"]).strip()
    match = _SUPPLIER_PREFIX.match(text)
    return Note(
        id=str(item["id"]),
        date=date.fromisoformat(item["date"]),
        supplier=match.group(1) if match else None,
        text=text,
    )
