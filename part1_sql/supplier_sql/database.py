import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

IN_MEMORY = ":memory:"


@contextmanager
def open_connection(db_path: str | Path = IN_MEMORY) -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(str(db_path))
    try:
        connection.execute("PRAGMA foreign_keys = ON;")  # off by default in SQLite
        yield connection
    finally:
        connection.close()


def execute_script(connection: sqlite3.Connection, script_path: Path) -> None:
    connection.executescript(script_path.read_text(encoding="utf-8"))
