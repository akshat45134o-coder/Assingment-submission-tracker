# AI-Assisted Development: Prompts, Errors, and Fixes Log

This log records the iterative prompts used during the AI-assisted design, implementation, testing, and documentation of the **Assignment Submission Tracker**, along with AI-generated/runtime errors encountered and how they were resolved.

## 1. Prompts Used During Development

1. **System Architecture & Database Schema Prompt:**
   > "Design a modular Python architecture for an Assignment Submission Tracker using FastAPI, SQLite (`assignments.db`), and Streamlit where Streamlit never accesses SQLite directly and all CRUD operations pass through REST API endpoints. Define the SQLite schema with a CHECK constraint for statuses `Pending`, `Submitted`, and `Late`, plus indexes on `student_usn`, `subject`, `status`, and `due_date`."

2. **Pydantic Validation & Business Rule Prompt:**
   > "Implement Pydantic v2 request/response schemas in `backend/schemas.py` with `compute_status(due_date, submitted_date)` so missing `submitted_date` yields `Pending`, `submitted_date > due_date` yields `Late`, and `submitted_date <= due_date` yields `Submitted`. Reject blank USNs, malformed USNs without digits, empty subjects, and invalid or out-of-range dates with clear messages."

3. **FastAPI REST API & CRUD Layer Prompt:**
   > "Build `backend/crud.py` and `backend/main.py` with endpoints `/health`, `/api/submissions/summary`, `/api/submissions` (supporting search, multi-field filters, and safe allowlisted sorting), `/api/submissions/{id}`, `POST`, `PUT`, and `DELETE`, returning HTTP 201 on create, 404 on missing IDs, and readable 400/422 errors."

4. **Streamlit Dashboard & CRUD Frontend Prompt:**
   > "Create a responsive Streamlit interface in `frontend/app.py` with KPI summary cards, status and subject breakdown charts, a searchable/filterable table with status color styling and CSV export, an Add Submission form with Pending toggle, and an Edit & Delete Record tab with deletion confirmation."

5. **Automated Test Suite Prompt:**
   > "Write pytest tests using FastAPI `TestClient` and isolated `tmp_path` SQLite databases (`ASSIGNMENTS_DB_PATH` override) to verify status boundary rules (`submitted_date == due_date`), validation errors, search/filtering, sorting, updates, and deletions."

6. **Documentation & Report Generation Prompt:**
   > "Generate `README.md`, `PROMPTS_LOG.md`, and a structured BMSIT&M project report (`.docx`) preserving the prescribed cover page, evaluation rubrics, evaluation sheet, and 12-chapter table of contents."

---

## 2. Errors Encountered and Fixes Applied

### Error 1: `TypeError: Object of type ValueError is not JSON serializable` in FastAPI Validation Handler
- **Where:** `backend/main.py` (`validation_exception_handler`)
- **Symptom:** Running `pytest` on `test_validation_rejects_empty_and_invalid_inputs` failed with `TypeError: Object of type ValueError is not JSON serializable` when Pydantic v2 raised a `ValueError` inside `@field_validator`.
- **Root Cause:** In Pydantic v2, `exc.errors()` embeds the raw Python exception instance under `err["ctx"]["error"]`, which `starlette.responses.JSONResponse` (`json.dumps`) cannot serialize directly.
- **Fix:** Replaced raw `exc.errors()` in the `JSONResponse` body with a sanitized `clean_errors` list containing stringified `field` and `message` keys (`str(err.get("msg", "Invalid value")).removeprefix("Value error, ")`). Also updated `status.HTTP_422_UNPROCESSABLE_ENTITY` to `status.HTTP_422_UNPROCESSABLE_CONTENT` to eliminate the Starlette deprecation warning.
- **Verification:** Re-ran `pytest -v`; all 7 test cases passed cleanly.

### Error 2: Empty String Handling for Optional `submitted_date` in JSON Payloads
- **Where:** `backend/schemas.py` (`SubmissionBase.normalize_empty_submitted_date`)
- **Symptom:** Frontend form submissions or API clients sending `"submitted_date": ""` instead of `null` triggered a date parsing error rather than treating the assignment as `Pending`.
- **Fix:** Added a `mode="before"` field validator on `submitted_date` that converts `None` or whitespace-only strings (`""`, `"   "`) into `None`, allowing `compute_status` to classify the record as `Pending`.

### Error 3: Offline Environment Dependency Installation inside Restricted Sandbox
- **Where:** `.venv` setup (`pip install`)
- **Symptom:** `pip install` inside the offline sandbox failed with `NewConnectionError / getaddrinfo failed` when attempting to reach PyPI.
- **Fix:** Kept all code execution and tests inside the standard sandbox while running only the isolated `pip install` step with network access enabled, then froze exact package versions in `requirements.txt`.
