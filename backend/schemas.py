"""Pydantic schemas and business-rule validation for Assignment Submission Tracker."""

from datetime import date
import re
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

SubmissionStatus = Literal["Pending", "Submitted", "Late"]
VALID_STATUSES: tuple[str, ...] = ("Pending", "Submitted", "Late")
USN_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9-]{3,19}$")
MIN_VALID_YEAR = 2000
MAX_VALID_YEAR = 2100


def compute_status(due_date: date, submitted_date: Optional[date]) -> SubmissionStatus:
    """Determine submission status from due_date and submitted_date.

    Business rule:
    - No submitted_date -> Pending
    - submitted_date > due_date -> Late
    - submitted_date <= due_date -> Submitted
    """
    if submitted_date is None:
        return "Pending"
    if submitted_date > due_date:
        return "Late"
    return "Submitted"


def _validate_reasonable_date(value: date, field_label: str) -> date:
    if value.year < MIN_VALID_YEAR or value.year > MAX_VALID_YEAR:
        raise ValueError(
            f"{field_label} year must be between {MIN_VALID_YEAR} and {MAX_VALID_YEAR}."
        )
    return value


class SubmissionBase(BaseModel):
    """Shared validated fields for creating or updating an assignment submission."""

    student_usn: str = Field(
        ...,
        description="Student University Seat Number (e.g., 1TD25CS023)",
        examples=["1TD25CS023"],
    )
    subject: str = Field(
        ...,
        description="Course or subject name (e.g., Data Structures)",
        examples=["AI-Assisted Software Engineering"],
    )
    due_date: date = Field(
        ...,
        description="Assignment due date in YYYY-MM-DD format",
        examples=["2026-12-20"],
    )
    submitted_date: Optional[date] = Field(
        default=None,
        description="Actual submission date in YYYY-MM-DD format, or null if Pending",
        examples=["2026-12-19"],
    )

    @field_validator("student_usn", mode="before")
    @classmethod
    def validate_student_usn(cls, value: object) -> str:
        if value is None or not isinstance(value, str):
            raise ValueError("Student USN is required and must be text.")
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("Student USN cannot be empty.")
        if not USN_PATTERN.match(cleaned):
            raise ValueError(
                "Student USN must be 4-20 characters long using only letters, digits, or hyphens (e.g., 1TD25CS023)."
            )
        if not any(ch.isdigit() for ch in cleaned):
            raise ValueError("Student USN must contain at least one digit (e.g., 1TD25CS023).")
        return cleaned

    @field_validator("subject", mode="before")
    @classmethod
    def validate_subject(cls, value: object) -> str:
        if value is None or not isinstance(value, str):
            raise ValueError("Subject is required and must be text.")
        cleaned = " ".join(value.strip().split())
        if not cleaned:
            raise ValueError("Subject cannot be empty.")
        if len(cleaned) < 2 or len(cleaned) > 100:
            raise ValueError("Subject must be between 2 and 100 characters.")
        if not any(ch.isalnum() for ch in cleaned):
            raise ValueError("Subject must include alphanumeric characters.")
        return cleaned

    @field_validator("due_date", mode="before")
    @classmethod
    def validate_due_date_not_empty(cls, value: object) -> object:
        if value is None or (isinstance(value, str) and not value.strip()):
            raise ValueError("Due Date is mandatory and must be in YYYY-MM-DD format.")
        return value

    @field_validator("due_date")
    @classmethod
    def validate_due_date_range(cls, value: date) -> date:
        return _validate_reasonable_date(value, "Due Date")

    @field_validator("submitted_date", mode="before")
    @classmethod
    def normalize_empty_submitted_date(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("submitted_date")
    @classmethod
    def validate_submitted_date_range(cls, value: Optional[date]) -> Optional[date]:
        if value is not None:
            return _validate_reasonable_date(value, "Submitted Date")
        return value


class SubmissionCreate(SubmissionBase):
    """Request schema for creating a new assignment submission."""


class SubmissionUpdate(SubmissionBase):
    """Request schema for updating an existing assignment submission."""


class SubmissionOut(BaseModel):
    """Response schema representing a stored assignment submission."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    student_usn: str
    subject: str
    due_date: str
    submitted_date: Optional[str]
    status: SubmissionStatus
    created_at: str
    updated_at: str


class SubjectBreakdown(BaseModel):
    """Per-subject status breakdown for dashboard analytics."""

    subject: str
    total: int
    pending: int
    submitted: int
    late: int


class SummaryOut(BaseModel):
    """Summary counts by status and subject breakdown."""

    total: int
    pending: int
    submitted: int
    late: int
    on_time_rate: float
    by_subject: list[SubjectBreakdown]


class HealthOut(BaseModel):
    """API health status response."""

    status: str
    database: str
