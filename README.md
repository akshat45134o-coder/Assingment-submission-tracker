# Assignment Submission Tracker

A full-stack digital assignment tracking application built with **Python**, **FastAPI**, **Streamlit**, and **SQLite** (`assignments.db`). All database operations are performed strictly through the FastAPI REST API backend.

## Problem Statement & Business Rules

- **Student USN:** `1TD25CS023` (Akshat)
- **Scenario:** Replace error-prone manual assignment tracking with a validated, searchable digital system.
- **Core Features:**
  1. Add a new submission with **Student USN**, **Subject**, **Due Date**, and optional **Submitted Date**.
  2. View all submission records in a formatted table with status highlighting and CSV export.
  3. Edit and delete existing submission records with confirmation.
  4. Search and filter records by keyword, Student USN, Subject, Due Date, Submitted Date, or Status (`Pending`, `Submitted`, `Late`), plus sorting.
  5. Automatic status tracking (`Pending`, `Submitted`, `Late`).
  6. Summary dashboard showing Total, Pending, Submitted, Late counts, On-Time Rate, and subject-wise breakdown charts.
- **Business Rule:** Submissions with a `Submitted Date` strictly after the `Due Date` are automatically flagged as **Late**. Submissions on or before the `Due Date` are marked **Submitted**, and submissions without a `Submitted Date` are marked **Pending**.
- **Validation:** Empty mandatory fields (`Student USN`, `Subject`, `Due Date`), malformed USNs, invalid dates, and invalid query filters are rejected with clear error messages.

## Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend UI | Streamlit (`frontend/app.py`) |
| REST API Backend | FastAPI + Pydantic v2 + Uvicorn (`backend/main.py`) |
| Database | SQLite (`assignments.db`, `backend/database.py`) |
| Testing | Pytest + FastAPI TestClient (`tests/test_api.py`) |
| Environment & VCS | Python Virtual Environment (`.venv`) & Git |

## Project Structure

```text
Assignment_Submission_Tracker/
├── assignments.db              # SQLite database file
├── backend/
│   ├── __init__.py
│   ├── crud.py                 # SQLite CRUD, filtering, and summary queries
│   ├── database.py             # SQLite connection manager and schema initialization
│   ├── main.py                 # FastAPI endpoints and validation error handler
│   ├── schemas.py              # Pydantic request/response models & business rules
│   └── seed.py                 # Sample dataset seeder
├── frontend/
│   └── app.py                  # Streamlit dashboard & CRUD UI (API-only)
├── screenshots/                # Application and Swagger UI screenshots
├── tests/
│   └── test_api.py             # Automated API & validation tests
├── PROMPTS_LOG.md              # Record of AI prompts, errors, and fixes
├── README.md
├── requirements.txt
└── run_app.ps1                 # Convenience launcher for backend + frontend
```

## Setup & Running Locally

### 1. Create and Activate Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Seed Sample Data (Optional)

```powershell
python -m backend.seed
```

### 3. Run the FastAPI Backend

```powershell
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Interactive Swagger API docs are available at `http://127.0.0.1:8000/docs`.

### 4. Run the Streamlit Frontend (in a second terminal)

```powershell
streamlit run frontend/app.py --server.port 8501
```

Or launch both together using PowerShell:

```powershell
.\run_app.ps1
```

### 5. Run Automated Tests

```powershell
pytest -v
```

## REST API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Health check and active SQLite database name |
| `GET` | `/api/submissions/summary` | Summary counts (`total`, `pending`, `submitted`, `late`, `on_time_rate`) & subject breakdown |
| `GET` | `/api/submissions` | List, search (`search`), filter (`student_usn`, `subject`, `status`, `due_date`, `submitted_date`), and sort records |
| `GET` | `/api/submissions/{submission_id}` | Fetch a single submission record by ID |
| `POST` | `/api/submissions` | Create a new submission (HTTP `201`) |
| `PUT` | `/api/submissions/{submission_id}` | Update a submission and recompute its status |
| `DELETE` | `/api/submissions/{submission_id}` | Delete a submission record |
