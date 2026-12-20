"""Part 6: answers questions from the supplier notes with Claude."""

from .assistant import NotesAssistant, ask
from .models import Answer, Note

__all__ = ["Answer", "Note", "NotesAssistant", "ask"]
