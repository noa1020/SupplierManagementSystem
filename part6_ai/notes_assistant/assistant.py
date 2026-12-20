import logging
from functools import cache

from .data_source import load_notes
from .llm import LanguageModel
from .mock_model import MockModel
from .models import Answer
from .prompt import SYSTEM_PROMPT, build_user_message
from .retrieval import KeywordRetriever

log = logging.getLogger(__name__)

NO_RELEVANT_NOTES = "The supplier notes contain no information about this."


class NotesAssistant:
    def __init__(self, retriever: KeywordRetriever, model: LanguageModel) -> None:
        self._retriever = retriever
        self._model = model

    def ask(self, question: str) -> Answer:
        question = question.strip()
        if not question:
            raise ValueError("question is empty")

        notes = self._retriever.retrieve(question)
        if not notes:
            # Nothing to base an answer on, so the model isn't asked and can't make one up.
            return Answer(question, NO_RELEVANT_NOTES, [], [])

        reply = self._model.complete(SYSTEM_PROMPT, build_user_message(question, notes))

        sent = {n.id for n in notes}
        unknown = [i for i in reply.note_ids if i not in sent]
        if unknown:
            log.warning("Model cited notes it was not given: %s", unknown)
        cited = [i for i in dict.fromkeys(reply.note_ids) if i in sent]
        return Answer(question, reply.answer, cited, notes)


@cache
def default_assistant() -> NotesAssistant:
    # The mock model needs no API key. For Claude: NotesAssistant(retriever, ClaudeModel()).
    return NotesAssistant(KeywordRetriever(load_notes()), MockModel())


def ask(question: str) -> Answer:
    """Answers a question from supplier_notes in task_data.json."""
    return default_assistant().ask(question)
