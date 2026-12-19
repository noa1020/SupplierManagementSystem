from typing import Any, Iterable

from .queries import QueryResult


class MarkdownFormatter:
    """Renders query results as Markdown tables."""

    def format(self, results: Iterable[QueryResult]) -> str:
        return "\n\n".join(self._format_one(r) for r in results) + "\n"

    def _format_one(self, result: QueryResult) -> str:
        definition = result.definition
        params = ", ".join(f"`:{k}` = `{v}`" for k, v in definition.params.items())
        return "\n".join(
            [
                f"## {definition.title}",
                "",
                f"Source: `sql/queries/{definition.sql_file.name}`  ",
                f"Parameters: {params or '—'}",
                "",
                self._table(result.columns, result.rows),
            ]
        )

    @staticmethod
    def _table(columns: list[str], rows: list[tuple[Any, ...]]) -> str:
        header = "| " + " | ".join(columns) + " |"
        divider = "| " + " | ".join("---" for _ in columns) + " |"
        body = ["| " + " | ".join(_cell(v) for v in row) + " |" for row in rows]
        return "\n".join([header, divider, *body])


def _cell(value: Any) -> str:
    return "NULL" if value is None else str(value)
