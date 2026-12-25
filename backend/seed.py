"""Seed sample records into assignments.db via the CRUD/API layer."""

from datetime import date

from backend import crud
from backend.database import init_db
from backend.schemas import SubmissionCreate

SAMPLE_SUBMISSIONS = [
    {
        "student_usn": "1TD25CS023",
        "subject": "AI-Assisted Software Development",
        "due_date": date(2026, 12, 20),
        "submitted_date": date(2026, 12, 18),
    },
    {
        "student_usn": "1TD25CS023",
        "subject": "Data Structures and Algorithms",
        "due_date": date(2026, 12, 22),
        "submitted_date": date(2026, 12, 24),
    },
    {
        "student_usn": "1TD25CS023",
        "subject": "Database Management Systems",
        "due_date": date(2026, 12, 29),
        "submitted_date": None,
    },
    {
        "student_usn": "1TD25CS011",
        "subject": "Operating Systems",
        "due_date": date(2026, 12, 15),
        "submitted_date": date(2026, 12, 15),
    },
    {
        "student_usn": "1TD25CS018",
        "subject": "Computer Networks",
        "due_date": date(2026, 12, 18),
        "submitted_date": date(2026, 12, 21),
    },
    {
        "student_usn": "1TD25CS034",
        "subject": "Data Structures and Algorithms",
        "due_date": date(2026, 12, 28),
        "submitted_date": None,
    },
    {
        "student_usn": "1TD25CS042",
        "subject": "Database Management Systems",
        "due_date": date(2026, 12, 19),
        "submitted_date": date(2026, 12, 17),
    },
    {
        "student_usn": "1TD25CS055",
        "subject": "AI-Assisted Software Development",
        "due_date": date(2026, 12, 14),
        "submitted_date": date(2026, 12, 16),
    },
]


def seed_if_empty() -> int:
    """Populate sample records only when the submissions table is empty."""
    init_db()
    existing = crud.list_submissions()
    if existing:
        return 0
    for item in SAMPLE_SUBMISSIONS:
        crud.create_submission(SubmissionCreate(**item))
    return len(SAMPLE_SUBMISSIONS)


if __name__ == "__main__":
    inserted = seed_if_empty()
    print(f"Seeded {inserted} assignment submission records.")
