"""FastAPI REST API entrypoint for Assignment Submission Tracker."""

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from backend import crud
from backend.database import get_db_path, init_db
from backend.schemas import (
    HealthOut,
    SubmissionCreate,
    SubmissionOut,
    SubmissionUpdate,
    SummaryOut,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema on server startup."""
    init_db()
    yield


app = FastAPI(
    title="Assignment Submission Tracker API",
    description=(
        "REST API for managing student assignment submissions with SQLite persistence, "
        "automatic Late status flagging, full CRUD, search/filtering, and dashboard analytics."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    """Format Pydantic validation errors into clear, JSON-safe API messages."""
    messages: list[str] = []
    clean_errors: list[dict[str, str]] = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
        msg = str(err.get("msg", "Invalid value")).removeprefix("Value error, ")
        formatted = f"{loc}: {msg}" if loc else msg
        messages.append(formatted)
        clean_errors.append({"field": loc or "body", "message": msg})
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": "; ".join(messages), "errors": clean_errors},
    )


@app.get("/health", response_model=HealthOut, tags=["System"])
def health_check() -> HealthOut:
    """Verify API availability and active SQLite database path."""
    return HealthOut(status="ok", database=get_db_path().name)


@app.get("/api/submissions/summary", response_model=SummaryOut, tags=["Dashboard"])
def get_submissions_summary() -> SummaryOut:
    """Return aggregate submission counts by status and subject."""
    return SummaryOut(**crud.get_summary())


@app.get("/api/submissions", response_model=list[SubmissionOut], tags=["Submissions"])
def list_submissions(
    search: Optional[str] = Query(default=None, description="Keyword search across key fields"),
    student_usn: Optional[str] = Query(default=None, description="Filter by Student USN"),
    subject: Optional[str] = Query(default=None, description="Filter by Subject"),
    status_filter: Optional[str] = Query(
        default=None,
        alias="status",
        description="Filter by status: Pending, Submitted, or Late",
    ),
    due_date: Optional[str] = Query(default=None, description="Filter by Due Date (YYYY-MM-DD)"),
    submitted_date: Optional[str] = Query(
        default=None, description="Filter by Submitted Date (YYYY-MM-DD)"
    ),
    sort_by: str = Query(default="id", description="Field to sort by"),
    sort_order: str = Query(default="desc", description="Sort order: asc or desc"),
) -> list[SubmissionOut]:
    """List, search, and filter assignment submissions."""
    try:
        records = crud.list_submissions(
            search=search,
            student_usn=student_usn,
            subject=subject,
            status=status_filter,
            due_date=due_date,
            submitted_date=submitted_date,
            sort_by=sort_by,
            sort_order=sort_order,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    return [SubmissionOut(**item) for item in records]


@app.get(
    "/api/submissions/{submission_id}",
    response_model=SubmissionOut,
    tags=["Submissions"],
)
def get_submission(submission_id: int) -> SubmissionOut:
    """Retrieve a single assignment submission by its ID."""
    record = crud.get_submission(submission_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Submission with ID {submission_id} was not found.",
        )
    return SubmissionOut(**record)


@app.post(
    "/api/submissions",
    response_model=SubmissionOut,
    status_code=status.HTTP_201_CREATED,
    tags=["Submissions"],
)
def create_submission(payload: SubmissionCreate) -> SubmissionOut:
    """Create a new assignment submission and auto-compute its status."""
    record = crud.create_submission(payload)
    return SubmissionOut(**record)


@app.put(
    "/api/submissions/{submission_id}",
    response_model=SubmissionOut,
    tags=["Submissions"],
)
def update_submission(submission_id: int, payload: SubmissionUpdate) -> SubmissionOut:
    """Update an existing assignment submission and recompute its status."""
    record = crud.update_submission(submission_id, payload)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Submission with ID {submission_id} was not found.",
        )
    return SubmissionOut(**record)


@app.delete("/api/submissions/{submission_id}", tags=["Submissions"])
def delete_submission(submission_id: int) -> dict[str, str]:
    """Delete an assignment submission by its ID."""
    deleted = crud.delete_submission(submission_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Submission with ID {submission_id} was not found.",
        )
    return {"message": f"Submission {submission_id} deleted successfully."}
