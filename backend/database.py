"""SQLite database configuration and initialization for Assignment Submission Tracker."""

from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3
from typing import Iterator

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "assignments.db"


def get_db_path() -> Path:
    """Return the configured SQLite database path."""
    override = os.environ.get("ASSIGNMENTS_DB_PATH")
    return Path(override) if override else DEFAULT_DB_PATH


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection configured with Row factory and foreign keys."""
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create the submissions table and indexes if they do not exist."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_usn TEXT NOT NULL,
                subject TEXT NOT NULL,
                due_date TEXT NOT NULL,
                submitted_date TEXT NULL,
                status TEXT NOT NULL CHECK (status IN ('Pending', 'Submitted', 'Late')),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_submissions_usn ON submissions(student_usn);"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_submissions_subject ON submissions(subject);"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_submissions_status ON submissions(status);"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_submissions_due_date ON submissions(due_date);"
        )
