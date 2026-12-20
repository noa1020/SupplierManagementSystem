from .models import Answer
from .prompt import SYSTEM_PROMPT, build_user_message


def format_markdown(answers: list[Answer], model: str) -> str:
    sections = [
        f"Model: {model}",
        "",
        "## System prompt (the same for every question)",
        "",
        "```text",
        SYSTEM_PROMPT,
        "```",
    ]
    for answer in answers:
        sections += ["", *_format_one(answer)]
    return "\n".join(sections) + "\n"


def _format_one(answer: Answer) -> list[str]:
    lines = [f"## {answer.question}", "", "**Retrieved notes**", ""]
    lines += [f"- `{n.id}` ({n.date}) {n.text}" for n in answer.retrieved] or ["- none"]
    if answer.retrieved:
        lines += [
            "",
            "**Prompt sent to the model** (user message)",
            "",
            "```text",
            build_user_message(answer.question, answer.retrieved),
            "```",
        ]
    lines += [
        "",
        f"**Answer:** {answer.text}",
        "",
        f"**Based on:** {', '.join(f'`{i}`' for i in answer.note_ids) or '—'}",
    ]
    return lines
