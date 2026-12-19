"""Usage: python -m delivery_report [--data FILE] [--output FILE]"""

import argparse
import json
import sys
from pathlib import Path

from .formatting import format_markdown
from .report import build_delivery_report

DEFAULT_DATA_FILE = Path(__file__).resolve().parents[2] / "task_data.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="delivery_report")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_FILE,
                        help="Path to task_data.json")
    parser.add_argument("--output", type=Path, default=None,
                        help="Save the report as Markdown")
    args = parser.parse_args(argv)

    try:
        delivery_log = json.loads(args.data.read_text(encoding="utf-8"))["delivery_log"]
    except FileNotFoundError:
        return fail(f"data file not found: {args.data}")
    except json.JSONDecodeError as error:
        return fail(f"{args.data} is not valid JSON ({error})")
    except (KeyError, TypeError):
        return fail(f"{args.data} has no 'delivery_log' collection")
    if not isinstance(delivery_log, list):
        return fail("'delivery_log' must be a list")

    report = format_markdown(build_delivery_report(delivery_log))
    sys.stdout.write(report)
    if args.output:
        args.output.write_text("# Part 5 — Delivery report results\n\n" + report, encoding="utf-8")
    return 0


def fail(message: str) -> int:
    print(f"Error: {message}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
