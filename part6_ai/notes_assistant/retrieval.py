import re
from typing import Iterable

from .models import Note

_WORD = re.compile(r"[^\W_]+")  # letters and digits in any script, Hebrew included

# "supplier" is in almost every note, so it says nothing about which note is relevant.
_STOPWORDS = frozenset("""
    a an and any are as at be been by did do does for from had has have how i in is it its
    me my of on or that the their there this to was were what when where which who why will with
    supplier
""".split())


def keywords(text: str) -> set[str]:
    """Lower-cased words without stop words, reduced to a rough singular form."""
    words = (word for word in _WORD.findall(text.casefold()) if word not in _STOPWORDS)
    return {stem for stem in map(_singular, words) if stem not in _STOPWORDS}


def _singular(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"  # deliveries -> delivery
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]  # issues -> issue
    return word


class KeywordRetriever:
    """Finds the notes relevant to a question.

    If the question names a supplier, the candidates are that supplier's notes, all of them
    up to `max_notes`: a relevant note often uses other words than the question
    ("damaged packaging" for "quality issues", "delayed" for "late").
    Otherwise, notes are ranked by the keywords they share with the question.
    The result is in date order, so the model can see which note is the most recent.
    """

    def __init__(self, notes: Iterable[Note], max_notes: int = 5) -> None:
        self._notes = list(notes)
        self._max_notes = max_notes
        self._suppliers = {n.supplier for n in self._notes if n.supplier}

    def retrieve(self, question: str) -> list[Note]:
        named = self._suppliers_named_in(question)
        query = keywords(question) - set().union(*(keywords(s) for s in named))

        if named:
            candidates = [n for n in self._notes if n.supplier in named]
        else:
            candidates = [n for n in self._notes if query & keywords(n.text)]

        ranked = sorted(
            candidates,
            key=lambda n: (len(query & keywords(n.text)), n.date),
            reverse=True,
        )
        return sorted(ranked[: self._max_notes], key=lambda n: (n.date, n.id))

    def _suppliers_named_in(self, question: str) -> set[str]:
        text = " ".join(_WORD.findall(question.casefold()))
        return {
            supplier for supplier in self._suppliers
            if re.search(rf"\b{re.escape(' '.join(_WORD.findall(supplier.casefold())))}\b", text)
        }
