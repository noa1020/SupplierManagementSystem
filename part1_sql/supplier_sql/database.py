import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Iterator

IN_MEMORY = ":memory:"


def connect(db_path: str | Path = IN_MEMORY) -> sqlite3.Connection:
    connection = sqlite3.connect(str(db_path))
    connection.execute("PRAGMA foreign_keys = ON;")  # off by default in SQLite
    return connection


@contextmanager
def open_connection(db_path: str | Path = IN_MEMORY) -> Iterator[sqlite3.Connection]:
    with closing(connect(db_path)) as connection:
        yield connection


def execute_script(connection: sqlite3.Connection, script_path: Path) -> None:
    connection.executescript(script_path.read_text(encoding="utf-8"))
