"""Automated API and business-rule test suite for Assignment Submission Tracker."""

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Provide a FastAPI TestClient backed by an isolated temporary SQLite database."""
    test_db = tmp_path / "test_assignments.db"
    monkeypatch.setenv("ASSIGNMENTS_DB_PATH", str(test_db))
    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "test_assignments.db"


def test_create_pending_submitted_and_late_statuses(client: TestClient):
    # Pending (no submitted_date)
    r_pending = client.post(
        "/api/submissions",
        json={
            "student_usn": "1td25cs023",
            "subject": "Database Management Systems",
            "due_date": "2026-12-28",
            "submitted_date": None,
        },
    )
    assert r_pending.status_code == 201
    pending_data = r_pending.json()
    assert pending_data["student_usn"] == "1TD25CS023"
    assert pending_data["status"] == "Pending"

    # Submitted (on due_date boundary)
    r_submitted = client.post(
        "/api/submissions",
        json={
            "student_usn": "1TD25CS023",
            "subject": "AI-Assisted Software Development",
            "due_date": "2026-12-20",
            "submitted_date": "2026-12-20",
        },
    )
    assert r_submitted.status_code == 201
    assert r_submitted.json()["status"] == "Submitted"

    # Late (after due_date)
    r_late = client.post(
        "/api/submissions",
        json={
            "student_usn": "1TD25CS018",
            "subject": "Operating Systems",
            "due_date": "2026-12-15",
            "submitted_date": "2026-12-17",
        },
    )
    assert r_late.status_code == 201
    assert r_late.json()["status"] == "Late"

    # Summary dashboard counts
    summary = client.get("/api/submissions/summary")
    assert summary.status_code == 200
    s = summary.json()
    assert s["total"] == 3
    assert s["pending"] == 1
    assert s["submitted"] == 1
    assert s["late"] == 1
    assert s["on_time_rate"] == 50.0


def test_validation_rejects_empty_and_invalid_inputs(client: TestClient):
    # Empty student USN
    r1 = client.post(
        "/api/submissions",
        json={
            "student_usn": "   ",
            "subject": "Algorithms",
            "due_date": "2026-12-20",
            "submitted_date": None,
        },
    )
    assert r1.status_code == 422
    assert "Student USN" in r1.json()["detail"]

    # Invalid USN (no digits / special characters)
    r2 = client.post(
        "/api/submissions",
        json={
            "student_usn": "INVALID@@@",
            "subject": "Algorithms",
            "due_date": "2026-12-20",
        },
    )
    assert r2.status_code == 422

    # Empty subject
    r3 = client.post(
        "/api/submissions",
        json={
            "student_usn": "1TD25CS023",
            "subject": "",
            "due_date": "2026-12-20",
        },
    )
    assert r3.status_code == 422
    assert "Subject" in r3.json()["detail"]

    # Missing due date
    r4 = client.post(
        "/api/submissions",
        json={
            "student_usn": "1TD25CS023",
            "subject": "Algorithms",
            "due_date": "",
        },
    )
    assert r4.status_code == 422

    # Invalid date string
    r5 = client.post(
        "/api/submissions",
        json={
            "student_usn": "1TD25CS023",
            "subject": "Algorithms",
            "due_date": "2026-99-99",
        },
    )
    assert r5.status_code == 422


def test_search_and_filter_records(client: TestClient):
    records = [
        {
            "student_usn": "1TD25CS023",
            "subject": "Data Structures",
            "due_date": "2026-12-20",
            "submitted_date": "2026-12-19",
        },
        {
            "student_usn": "1TD25CS099",
            "subject": "Computer Networks",
            "due_date": "2026-12-18",
            "submitted_date": "2026-12-21",
        },
        {
            "student_usn": "1TD25CS023",
            "subject": "Computer Networks",
            "due_date": "2026-12-28",
            "submitted_date": None,
        },
    ]
    for item in records:
        assert client.post("/api/submissions", json=item).status_code == 201

    # Filter by status
    late_res = client.get("/api/submissions", params={"status": "Late"})
    assert late_res.status_code == 200
    assert len(late_res.json()) == 1
    assert late_res.json()[0]["student_usn"] == "1TD25CS099"

    # Filter by USN
    usn_res = client.get("/api/submissions", params={"student_usn": "1TD25CS023"})
    assert usn_res.status_code == 200
    assert len(usn_res.json()) == 2

    # Search by keyword
    search_res = client.get("/api/submissions", params={"search": "Networks"})
    assert search_res.status_code == 200
    assert len(search_res.json()) == 2

    # Invalid status filter returns 400
    bad_filter = client.get("/api/submissions", params={"status": "Unknown"})
    assert bad_filter.status_code == 400


def test_update_and_delete_record(client: TestClient):
    created = client.post(
        "/api/submissions",
        json={
            "student_usn": "1TD25CS023",
            "subject": "Cloud Computing",
            "due_date": "2026-12-20",
            "submitted_date": None,
        },
    ).json()
    sub_id = created["id"]
    assert created["status"] == "Pending"

    # Update to submitted after due date -> becomes Late
    updated = client.put(
        f"/api/submissions/{sub_id}",
        json={
            "student_usn": "1TD25CS023",
            "subject": "Cloud Computing",
            "due_date": "2026-12-20",
            "submitted_date": "2026-12-23",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "Late"

    # Get by ID
    fetched = client.get(f"/api/submissions/{sub_id}")
    assert fetched.status_code == 200
    assert fetched.json()["submitted_date"] == "2026-12-23"

    # Delete
    deleted = client.delete(f"/api/submissions/{sub_id}")
    assert deleted.status_code == 200

    # Confirm 404 after delete
    after_delete = client.get(f"/api/submissions/{sub_id}")
    assert after_delete.status_code == 404


def test_update_resets_status_to_pending_and_handles_missing_ids(client: TestClient):
    created = client.post(
        "/api/submissions",
        json={
            "student_usn": "1TD25CS023",
            "subject": "Software Engineering",
            "due_date": "2026-12-20",
            "submitted_date": "2026-12-22",
        },
    ).json()
    assert created["status"] == "Late"

    # Clearing submitted_date flips status back to Pending
    reverted = client.put(
        f"/api/submissions/{created['id']}",
        json={
            "student_usn": "1TD25CS023",
            "subject": "Software Engineering",
            "due_date": "2026-12-20",
            "submitted_date": None,
        },
    )
    assert reverted.status_code == 200
    assert reverted.json()["status"] == "Pending"

    # Nonexistent IDs return 404
    assert client.put(
        "/api/submissions/99999",
        json={
            "student_usn": "1TD25CS023",
            "subject": "Software Engineering",
            "due_date": "2026-12-20",
            "submitted_date": None,
        },
    ).status_code == 404
    assert client.delete("/api/submissions/99999").status_code == 404


def test_invalid_date_filter_and_sorting(client: TestClient):
    client.post(
        "/api/submissions",
        json={
            "student_usn": "1TD25CS020",
            "subject": "Operating Systems",
            "due_date": "2026-12-10",
            "submitted_date": "2026-12-09",
        },
    )
    client.post(
        "/api/submissions",
        json={
            "student_usn": "1TD25CS010",
            "subject": "Algorithms",
            "due_date": "2026-12-12",
            "submitted_date": None,
        },
    )

    sorted_res = client.get(
        "/api/submissions", params={"sort_by": "student_usn", "sort_order": "asc"}
    )
    assert sorted_res.status_code == 200
    usns = [row["student_usn"] for row in sorted_res.json()]
    assert usns == ["1TD25CS010", "1TD25CS020"]

    bad_date = client.get("/api/submissions", params={"due_date": "20-12-2026"})
    assert bad_date.status_code == 400
    assert "YYYY-MM-DD" in bad_date.json()["detail"]

