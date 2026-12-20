from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Note:
    id: str
    date: date
    supplier: str | None  # from the "Supplier Name: ..." prefix, if there is one
    text: str


@dataclass(frozen=True)
class ModelReply:
    """What the language model returned, before it is checked."""

    answer: str
    note_ids: list[str]


@dataclass(frozen=True)
class Answer:
    question: str
    text: str
    note_ids: list[str]  # notes the answer is based on; always a subset of `retrieved`
    retrieved: list[Note]  # notes that were sent to the model
