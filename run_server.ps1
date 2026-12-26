$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    Write-Error "Virtual environment not found. Run: python -m venv .venv"
    exit 1
}

& $python -m uvicorn server.main:app --host 127.0.0.1 --port 8000
