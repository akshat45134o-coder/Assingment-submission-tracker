$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $Root ".venv\Scripts\python.exe"

Write-Host "Seeding assignments.db if empty..."
& $Python -m backend.seed

Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..."
Start-Process -FilePath $Python -ArgumentList "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000" -WorkingDirectory $Root

Write-Host "Starting Streamlit frontend on http://127.0.0.1:8501 ..."
& $Python -m streamlit run (Join-Path $Root "frontend\app.py") --server.port 8501
