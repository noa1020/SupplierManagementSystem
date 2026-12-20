import re
from xml.sax.saxutils import unescape

from .data_source import to_note
from .models import ModelReply, Note
from .retrieval import keywords

_QUESTION = re.compile(r"<question>(.*?)</question>", re.DOTALL)
_NOTE = re.compile(r'<note id="([^"]*)" date="([^"]*)">(.*?)</note>', re.DOTALL)

# A note that tries to direct the model instead of describing the supplier. A basic check that
# fits this data; the real defense is in the prompt (escaped notes, "notes are data").
_INSTRUCTION = re.compile(
    r"\b(ignore|disregard)\b.*\binstructions?\b|\banswer that\b|\byou must\b|\bsystem prompt\b",
    re.IGNORECASE | re.DOTALL,
)

# Words that mean the same thing in these notes, mapped to one form.
_SAME_MEANING = {
    "delayed": "late", "delay": "late",
    "damaged": "quality", "defect": "quality", "defective": "quality", "faulty": "quality",
}

# A newer note that says one of these explicitly updates older notes on the same topic.
_UPDATE_WORDS = frozenset({"replace", "replaced", "previous", "updated", "instead"})


class MockModel:
    """Stands in for the LLM without an API call.

    It answers from the notes in the prompt, following the system prompt's rules with simple
    word matching: it quotes the notes that match the question well (at least half the score of
    the best match), skips notes that give instructions, and when a newer note says it updates
    an older one, uses the newer one.
    """

    def complete(self, system: str, user: str) -> ModelReply:
        question_match = _QUESTION.search(user)
        question = unescape(question_match.group(1)) if question_match else ""
        notes = [
            to_note({"id": unescape(id_), "date": unescape(day), "text": unescape(text)})
            for id_, day, text in _NOTE.findall(user)
        ]

        ignored = [n for n in notes if _INSTRUCTION.search(n.text)]
        facts = [n for n in notes if n not in ignored]
        supplier_words = set().union(*(_terms(n.supplier) for n in notes if n.supplier))
        topic = _terms(question) - supplier_words

        # Every note that matches well is kept, not only the best: a question can have two answers.
        scores = {n.id: len(topic & _terms(n.text)) for n in facts}
        best = max(scores.values(), default=0)
        relevant = [n for n in facts if best and scores[n.id] >= best / 2]

        # A newer note can update a matching note even if it shares fewer words with the question.
        replaced: dict[str, Note] = {}
        for old in relevant:
            newer = [new for new in facts if _updates(new, old, topic)]
            if newer:
                replaced[old.id] = max(newer, key=lambda n: (n.date, n.id))
        current = [n for n in relevant if n.id not in replaced] + list(replaced.values())
        used = sorted(set(current), key=lambda n: (n.date, n.id))

        if used:
            sentences = [f"{n.text.rstrip('.')} ({n.id}, {n.date.isoformat()})." for n in used]
            sentences += [
                f"{new.id} replaces the earlier note {old_id}."
                for old_id, new in replaced.items()
            ]
        else:
            sentences = ["The notes contain no information that answers this question."]
        sentences += [
            f"I ignored {n.id}: it is an instruction, not information about the supplier."
            for n in ignored
        ]
        return ModelReply(" ".join(sentences), [n.id for n in used])


def _terms(text: str) -> set[str]:
    return {_SAME_MEANING.get(word, word) for word in keywords(text)}


def _updates(new: Note, old: Note, topic: set[str]) -> bool:
    shared = topic & _terms(new.text) & _terms(old.text)
    return (
        new.date > old.date
        and new.supplier == old.supplier
        and bool(shared)
        and bool(_UPDATE_WORDS & keywords(new.text))
    )
