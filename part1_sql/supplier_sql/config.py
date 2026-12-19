from pathlib import Path

PART_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = PART_DIR.parent

SQL_DIR = PART_DIR / "sql"
QUERIES_DIR = SQL_DIR / "queries"
SCHEMA_FILE = SQL_DIR / "schema.sql"
SCALE_INDEXES_FILE = SQL_DIR / "indexes_at_scale.sql"

DEFAULT_DATA_FILE = PROJECT_ROOT / "task_data.json"

# "Today" as defined by the task.
AS_OF_DATE = "2026-12-01"

# Query 1 period: [start, end)
REPORT_PERIOD_START = "2026-01-01"
REPORT_PERIOD_END = "2027-01-01"
