import json
from typing import Any, Protocol

from .models import ModelReply
from .prompt import REPLY_SCHEMA

DEFAULT_MODEL = "claude-opus-5-5"


class ModelError(Exception):
    """The model's response can't be used."""


class LanguageModel(Protocol):
    def complete(self, system: str, user: str) -> ModelReply: ...


class ClaudeModel:
    """Sends the prompt to Claude and returns its structured reply."""

    def __init__(self, client: Any = None, model: str = DEFAULT_MODEL, effort: str = "medium") -> None:
        if client is None:
            import anthropic  # imported here, so the mock runs without the package installed

            client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
        self._client = client
        self._model = model
        self._effort = effort

    def complete(self, system: str, user: str) -> ModelReply:
        response = self._client.beta.messages.create(
            model=self._model,
            max_tokens=16000,
            system=system,
            messages=[{"role": "user", "content": user}],
            # The JSON schema guarantees the reply's shape, so there is no free text to parse.
            output_config={
                "effort": self._effort,
                "format": {"type": "json_schema", "schema": REPLY_SCHEMA},
            },
            # If a safety classifier declines, the API retries on a fallback model in the same call.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )

        if response.stop_reason == "refusal":
            raise ModelError("the model declined to answer")
        if response.stop_reason == "max_tokens":
            raise ModelError("the model's reply was cut off")
        return parse_reply(_final_text(response.content))


def _final_text(content: list[Any]) -> str:
    """The text written by the model that finished the turn.

    A `fallback` block marks where another model took over; text before it is discarded.
    """
    parts: list[str] = []
    for block in content:
        if block.type == "fallback":
            parts.clear()
        elif block.type == "text":
            parts.append(block.text)
    return "".join(parts)


def parse_reply(text: str) -> ModelReply:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise ModelError(f"the model's reply is not valid JSON ({error})") from error

    if not isinstance(data, dict):
        raise ModelError("the model's reply is not a JSON object")
    answer, note_ids = data.get("answer"), data.get("note_ids")
    if not isinstance(answer, str) or not answer.strip():
        raise ModelError("the model's reply has no answer")
    if not isinstance(note_ids, list) or not all(isinstance(i, str) for i in note_ids):
        raise ModelError("the model's reply has invalid note ids")
    return ModelReply(answer=answer.strip(), note_ids=note_ids)
