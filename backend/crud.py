"""CRUD and analytics operations backed by SQLite."""

from datetime import date, datetime, timezone
from typing import Optional

from backend.database import get_connection
from backend.schemas import (
    SubmissionCreate,
    SubmissionUpdate,
    VALID_STATUSES,
    compute_status,
)

ALLOWED_SORT_COLUMNS = {
    "id": "id",
    "student_usn": "student_usn",
    "subject": "subject",
    "due_date": "due_date",
    "submitted_date": "submitted_date",
    "status": "status",
    "updated_at": "updated_at",
}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _row_to_dict(row) -> dict:
    return {
        "id": row["id"],
        "student_usn": row["student_usn"],
        "subject": row["subject"],
        "due_date": row["due_date"],
        "submitted_date": row["submitted_date"],
        "status": row["status"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _validate_iso_date_filter(raw_value: str, label: str) -> str:
    cleaned = raw_value.strip()
    try:
        date.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValueError(f"{label} filter must be a valid YYYY-MM-DD date.") from exc
    return cleaned


def create_submission(payload: SubmissionCreate) -> dict:
    """Insert a new submission record and compute its status."""
    status = compute_status(payload.due_date, payload.submitted_date)
    now = _utc_now_iso()
    due_str = payload.due_date.isoformat()
    sub_str = payload.submitted_date.isoformat() if payload.submitted_date else None

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO submissions (
                student_usn, subject, due_date, submitted_date, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (
                payload.student_usn,
                payload.subject,
                due_str,
                sub_str,
                status,
                now,
                now,
            ),
        )
        new_id = cursor.lastrowid
        row = conn.execute(
            "SELECT * FROM submissions WHERE id = ?;", (new_id,)
        ).fetchone()
    return _row_to_dict(row)


def list_submissions(
    *,
    search: Optional[str] = None,
    student_usn: Optional[str] = None,
    subject: Optional[str] = None,
    status: Optional[str] = None,
    due_date: Optional[str] = None,
    submitted_date: Optional[str] = None,
    sort_by: str = "id",
    sort_order: str = "desc",
) -> list[dict]:
    """Return submissions matching optional search and field filters."""
    clauses: list[str] = []
    params: list[str] = []

    if search and search.strip():
        term = f"%{search.strip()}%"
        clauses.append(
            "(student_usn LIKE ? COLLATE NOCASE "
            "OR subject LIKE ? COLLATE NOCASE "
            "OR status LIKE ? COLLATE NOCASE "
            "OR due_date LIKE ? "
            "OR COALESCE(submitted_date, '') LIKE ?)"
        )
        params.extend([term, term, term, term, term])

    if student_usn and student_usn.strip():
        clauses.append("student_usn LIKE ? COLLATE NOCASE")
        params.append(f"%{student_usn.strip()}%")

    if subject and subject.strip():
        clauses.append("subject LIKE ? COLLATE NOCASE")
        params.append(f"%{subject.strip()}%")

    if status and status.strip():
        normalized_status = status.strip().capitalize()
        if normalized_status not in VALID_STATUSES:
            raise ValueError(
                f"Invalid status filter '{status}'. Allowed values: {', '.join(VALID_STATUSES)}."
            )
        clauses.append("status = ?")
        params.append(normalized_status)

    if due_date and due_date.strip():
        clauses.append("due_date = ?")
        params.append(_validate_iso_date_filter(due_date, "Due Date"))

    if submitted_date and submitted_date.strip():
        clauses.append("submitted_date = ?")
        params.append(_validate_iso_date_filter(submitted_date, "Submitted Date"))

    sort_col = ALLOWED_SORT_COLUMNS.get(sort_by)
    if sort_col is None:
        raise ValueError(
            f"Invalid sort_by '{sort_by}'. Allowed: {', '.join(ALLOWED_SORT_COLUMNS)}."
        )
    direction = "ASC" if sort_order.lower() == "asc" else "DESC"

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = f"SELECT * FROM submissions {where_sql} ORDER BY {sort_col} {direction}, id DESC;"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_dict(row) for row in rows]


def get_submission(submission_id: int) -> Optional[dict]:
    """Return a single submission by ID or None if not found."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM submissions WHERE id = ?;", (submission_id,)
        ).fetchone()
    return _row_to_dict(row) if row else None


def update_submission(submission_id: int, payload: SubmissionUpdate) -> Optional[dict]:
    """Update an existing submission and recompute its status."""
    status = compute_status(payload.due_date, payload.submitted_date)
    now = _utc_now_iso()
    due_str = payload.due_date.isoformat()
    sub_str = payload.submitted_date.isoformat() if payload.submitted_date else None

    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM submissions WHERE id = ?;", (submission_id,)
        ).fetchone()
        if existing is None:
            return None

        conn.execute(
            """
            UPDATE submissions
            SET student_usn = ?,
                subject = ?,
                due_date = ?,
                submitted_date = ?,
                status = ?,
                updated_at = ?
            WHERE id = ?;
            """,
            (
                payload.student_usn,
                payload.subject,
                due_str,
                sub_str,
                status,
                now,
                submission_id,
            ),
        )
        row = conn.execute(
            "SELECT * FROM submissions WHERE id = ?;", (submission_id,)
        ).fetchone()
    return _row_to_dict(row)


def delete_submission(submission_id: int) -> bool:
    """Delete a submission by ID. Returns True if a row was deleted."""
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM submissions WHERE id = ?;", (submission_id,)
        )
        return cursor.rowcount > 0


def get_summary() -> dict:
    """Return overall status counts and per-subject breakdown."""
    with get_connection() as conn:
        totals_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END), 0) AS pending,
                COALESCE(SUM(CASE WHEN status = 'Submitted' THEN 1 ELSE 0 END), 0) AS submitted,
                COALESCE(SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END), 0) AS late
            FROM submissions;
            """
        ).fetchone()

        subject_rows = conn.execute(
            """
            SELECT
                subject,
                COUNT(*) AS total,
                COALESCE(SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END), 0) AS pending,
                COALESCE(SUM(CASE WHEN status = 'Submitted' THEN 1 ELSE 0 END), 0) AS submitted,
                COALESCE(SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END), 0) AS late
            FROM submissions
            GROUP BY subject
            ORDER BY total DESC, subject ASC;
            """
        ).fetchall()

    total = totals_row["total"]
    pending = totals_row["pending"]
    submitted = totals_row["submitted"]
    late = totals_row["late"]
    completed = submitted + late
    on_time_rate = round((submitted / completed) * 100.0, 1) if completed > 0 else 0.0

    return {
        "total": total,
        "pending": pending,
        "submitted": submitted,
        "late": late,
        "on_time_rate": on_time_rate,
        "by_subject": [
            {
                "subject": r["subject"],
                "total": r["total"],
                "pending": r["pending"],
                "submitted": r["submitted"],
                "late": r["late"],
            }
            for r in subject_rows
        ],
    }
