"""Usage: python -m notes_assistant [QUESTION ...] [--llm mock|claude] [--output FILE]"""

import argparse
import sys
from pathlib import Path

from .assistant import NotesAssistant
from .data_source import DEFAULT_DATA_FILE, load_notes
from .formatting import format_markdown
from .llm import DEFAULT_MODEL, ClaudeModel, LanguageModel, ModelError
from .mock_model import MockModel
from .retrieval import KeywordRetriever

TASK_QUESTIONS = [
    "Why were Gamma Plastics deliveries late?",
    "What is the current lead time of Alpha Components?",
    "What are the payment terms of Delta Electronics?",
    "Were there any quality issues with Beta Logistics?",
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="notes_assistant")
    parser.add_argument("questions", nargs="*", default=TASK_QUESTIONS,
                        help="Questions to ask (default: the four from the task)")
    parser.add_argument("--llm", choices=["mock", "claude"], default="mock",
                        help="mock: answers from the notes by word matching, no API call (default); "
                             "claude: Claude API, needs ANTHROPIC_API_KEY")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_FILE,
                        help="Path to task_data.json")
    parser.add_argument("--output", type=Path, default=None,
                        help="Save the results as Markdown")
    args = parser.parse_args(argv)

    if args.llm == "claude":
        try:
            model: LanguageModel = ClaudeModel()
        except ImportError:
            return fail("the anthropic package isn't installed. Run: pip install -r requirements.txt")
        model_name = DEFAULT_MODEL
    else:
        model, model_name = MockModel(), "mock (answers from the notes by word matching, no API call)"
    assistant = NotesAssistant(KeywordRetriever(load_notes(args.data)), model)

    try:
        answers = [assistant.ask(question) for question in args.questions]
    except (ModelError, ValueError) as error:
        return fail(str(error))
    except Exception as error:
        message = claude_error_message(error) if args.llm == "claude" else None
        if message is None:
            raise
        return fail(message)

    report = format_markdown(answers, model_name)
    sys.stdout.write(report)
    if args.output:
        args.output.write_text("# Part 6 — Answers from the supplier notes\n\n" + report, encoding="utf-8")
    return 0


def claude_error_message(error: Exception) -> str | None:
    """A readable message for a Claude API error, or None if the error is something else."""
    import anthropic

    if isinstance(error, anthropic.AuthenticationError):
        return "the API key was rejected. Check ANTHROPIC_API_KEY."
    if isinstance(error, anthropic.PermissionDeniedError):
        return f"the API key isn't allowed to do this ({error.message})"
    if isinstance(error, anthropic.RateLimitError):
        return "rate limited, even after retries. Try again in a minute."
    if isinstance(error, anthropic.APIStatusError):
        return f"the API returned {error.status_code}: {error.message}"
    if isinstance(error, anthropic.APIConnectionError):
        return "couldn't reach the Claude API. Check the network connection."
    if isinstance(error, TypeError) and "authentication" in str(error):  # SDK: no credentials
        return "no credentials found. Set ANTHROPIC_API_KEY, or run without --llm claude."
    return None


def fail(message: str) -> int:
    print(f"Error: {message}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
