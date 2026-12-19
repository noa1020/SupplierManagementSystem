"""Usage: python -m supplier_sql [--data FILE] [--db FILE] [--output FILE]"""

import argparse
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

    with open_connection(args.db) as connection:
        execute_script(connection, config.SCHEMA_FILE)
        SqliteDataLoader(connection).load(JsonDataSource(args.data).read())
        if args.with_scale_indexes:
            execute_script(connection, config.SCALE_INDEXES_FILE)

        executor = QueryExecutor(connection)
        results = [executor.run(query) for query in ALL_QUERIES]

    report = MarkdownFormatter().format(results)
    sys.stdout.write(report)
    if args.output:
        args.output.write_text("# Part 1 — Query results\n\n" + report, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
