# MiniEDR - Phase 1: Windows Process Telemetry

Phase 1 is a lightweight Windows endpoint-monitoring foundation for a student cybersecurity project.

## What it does

- Detects newly created processes.
- Avoids generating events for the initial process baseline.
- Tracks PID and PPID.
- Handles PID reuse by using PID + process creation time as the internal process key.
- Collects process name, username, command line, executable path, creation time, and status.
- Collects parent process name, executable path, and command line.
- Sends telemetry to a local FastAPI server.
- Exposes event and process-tree API endpoints.

## Project structure

```text
MiniEDR-Phase1/
├── agent/
│   ├── __init__.py
│   ├── config.py
│   └── process_monitor.py
├── server/
│   └── main.py
├── requirements.txt
├── run_agent.ps1
├── run_server.ps1
└── README.md
```

## Windows PowerShell setup

Open PowerShell and move to the project directory:

```powershell
cd "D:\mini EDR\phase 1\MiniEDR-Phase1\MiniEDR-Phase1"
```

Create the environment once:

```powershell
python -m venv .venv
```

If PowerShell blocks `Activate.ps1` for this session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Activate and install dependencies:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Start the server

PowerShell 1:

```powershell
python -m uvicorn server.main:app --host 127.0.0.1 --port 8000
```

## Start the agent

PowerShell 2:

```powershell
python -m agent.process_monitor
```

The agent creates a baseline and then reports newly created processes.

## Test it

PowerShell 3:

```powershell
notepad
```

Then try:

```powershell
calc
```

The agent should print entries similar to:

```text
[PROCESS] notepad.exe | PID=20168 | PPID=27900 | PARENT=explorer.exe
```

## API endpoints

### Health

```text
GET http://127.0.0.1:8000/
```

### All collected events

```text
GET http://127.0.0.1:8000/events
```

### Process-tree telemetry

```text
GET http://127.0.0.1:8000/process-tree
```

### Clear events

```text
DELETE http://127.0.0.1:8000/events
```

## Example event

```json
{
  "event_type": "PROCESS_CREATE",
  "pid": 20168,
  "ppid": 27900,
  "process_name": "notepad.exe",
  "username": "DOMAIN\\user",
  "cmdline": "C:\\Windows\\System32\\notepad.exe",
  "executable": "C:\\Windows\\System32\\notepad.exe",
  "parent_name": "explorer.exe",
  "parent_executable": "C:\\Windows\\explorer.exe"
}
```

## Next phase

Phase 2 will add network telemetry, file monitoring, SHA-256 hashing, and a detection engine.
