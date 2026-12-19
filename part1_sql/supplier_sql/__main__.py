"""Usage: python -m supplier_sql [--data FILE] [--db FILE] [--output FILE]"""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from . import config
from .data_source import JsonDataSource
from .database import IN_MEMORY, execute_script, open_connection
from .formatting import MarkdownFormatter
from .loader import SqliteDataLoader
from .queries import ALL_QUERIES, QueryExecutor


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="supplier_sql")
    parser.add_argument("--data", type=Path, default=config.DEFAULT_DATA_FILE,
                        help="Path to task_data.json")
    parser.add_argument("--db", default=IN_MEMORY,
                        help="SQLite file to create (default: in-memory)")
    parser.add_argument("--output", type=Path, default=None,
                        help="Save the results as Markdown")
    parser.add_argument("--with-scale-indexes", action="store_true",
                        help="Apply sql/indexes_at_scale.sql")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    try:
        dataset = JsonDataSource(args.data).read()
    except FileNotFoundError:
        return fail(f"data file not found: {args.data}")
    except json.JSONDecodeError as error:
        return fail(f"{args.data} is not valid JSON ({error})")
    except (KeyError, TypeError, ValueError) as error:
        return fail(f"{args.data} has an unexpected structure ({error!r})")

    with open_connection(args.db) as connection:
        execute_script(connection, config.SCHEMA_FILE)
        try:
            SqliteDataLoader(connection).load(dataset)
        except sqlite3.IntegrityError as error:
            return fail(f"invalid data, nothing was loaded ({error})")
        if args.with_scale_indexes:
            execute_script(connection, config.SCALE_INDEXES_FILE)

        executor = QueryExecutor(connection)
        results = [executor.run(query) for query in ALL_QUERIES]

    report = MarkdownFormatter().format(results)
    sys.stdout.write(report)
    if args.output:
        args.output.write_text("# Part 1 — Query results\n\n" + report, encoding="utf-8")
    return 0


def fail(message: str) -> int:
    print(f"Error: {message}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
