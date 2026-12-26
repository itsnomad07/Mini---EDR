# MiniEDR

**Lightweight Windows Endpoint Detection and Response (EDR) prototype**

MiniEDR is a placement-focused cybersecurity project developed incrementally. The current implementation is **Phase 1: Windows process telemetry and central event collection**.

> Phase 1 is a telemetry foundation, not a complete production EDR. Detection and response capabilities are planned for later phases.

## Current status

- [x] Phase 1 - Process telemetry
- [ ] Phase 2 - Network telemetry
- [ ] Phase 2 - File monitoring and SHA-256 hashing
- [ ] Phase 3 - Detection engine
- [ ] Phase 3 - Risk scoring and alert correlation
- [ ] Phase 4 - Security dashboard
- [ ] Phase 5 - Investigation and response actions
- [ ] Phase 6 - MITRE ATT&CK mapping and hardening

## Architecture

```text
+----------------------- Windows Endpoint -----------------------+
|                                                                |
|  +------------------+        JSON/HTTP        +--------------+ |
|  |  MiniEDR Agent   | ----------------------> | FastAPI      | |
|  |                  |                         | Collector    | |
|  | - Process scan   |                         |              | |
|  | - PID / PPID     |                         | /events      | |
|  | - Command line   |                         | /process-tree| |
|  | - Parent process |                         +--------------+ |
|  +------------------+                                  |       |
|                                                        v       |
|                                                In-memory store |
+----------------------------------------------------------------+
```

## Phase 1 data flow

```text
Windows process
      |
      v
psutil process enumeration
      |
      v
PID + creation time identity
      |
      v
Process enrichment
(name, user, cmdline, executable, status, parent)
      |
      v
Normalized PROCESS_CREATE event
      |
      v
HTTP POST /events
      |
      v
FastAPI collector
```

## Features

### Endpoint agent

- Detects newly observed Windows processes.
- Creates an initial baseline so existing processes are not reported as new.
- Uses **PID + process creation time** to reduce errors caused by PID reuse.
- Collects PID, PPID, process name, username, command line, executable path, creation time, process status, and parent process metadata.
- Handles common process-race and permission errors from psutil.
- Sends normalized JSON telemetry to a local FastAPI collector.

### FastAPI collector

- Receives process telemetry at `POST /events`.
- Validates incoming events with a typed Pydantic model.
- Records server receive time.
- Provides `GET /events`.
- Provides `GET /process-tree`.
- Provides `DELETE /events` for development/testing.
- Uses a lock around the in-memory event store.

## Project structure

```text
Mini---EDR/
|-- agent/
|   |-- __init__.py
|   |-- config.py
|   |-- process_monitor.py
|-- server/
|   |-- main.py
|-- tests/
|   |-- test_api.py
|   |-- test_process_monitor.py
|-- .github/
|   |-- workflows/
|       |-- tests.yml
|-- .gitignore
|-- LICENSE
|-- requirements.txt
|-- requirements-dev.txt
|-- run_agent.ps1
|-- run_server.ps1
|-- README.md
```

## Requirements

- Windows 10/11
- Python 3.11+ recommended
- PowerShell 5.1+ or PowerShell 7+

## Quick start on Windows

Clone the repository:

```powershell
git clone https://github.com/itsnomad07/Mini---EDR.git
cd Mini---EDR
```

Create a virtual environment:

```powershell
python -m venv .venv
```

If PowerShell blocks the activation script for the current session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install runtime and development dependencies:

```powershell
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

## Run the collector

PowerShell 1:

```powershell
python -m uvicorn server.main:app --host 127.0.0.1 --port 8000
```

The API will be available at `http://127.0.0.1:8000`.

Interactive API documentation is available at:

```text
http://127.0.0.1:8000/docs
```

## Run the agent

PowerShell 2:

```powershell
python -m agent.process_monitor
```

The agent creates a baseline and then reports newly observed processes.

## Test the agent

PowerShell 3:

```powershell
notepad
```

or:

```powershell
calc
```

Example output:

```text
[PROCESS] notepad.exe | PID=20168 | PPID=27900 | PARENT=explorer.exe
```

Query collected events:

```text
GET http://127.0.0.1:8000/events
```

Query the latest process-tree snapshot:

```text
GET http://127.0.0.1:8000/process-tree
```

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Health/status information |
| POST | `/events` | Receive a validated process event |
| GET | `/events` | Return collected events |
| GET | `/process-tree` | Return the latest event per PID |
| DELETE | `/events` | Clear in-memory events for testing |

## Example event

```json
{
  "event_type": "PROCESS_CREATE",
  "timestamp": "2026-11-18T10:00:00+00:00",
  "pid": 20168,
  "ppid": 27900,
  "process_name": "notepad.exe",
  "username": "DOMAIN\\user",
  "cmdline": "C:\\Windows\\System32\\notepad.exe",
  "executable": "C:\\Windows\\System32\\notepad.exe",
  "create_time": 1763460000.0,
  "status": "running",
  "parent_name": "explorer.exe",
  "parent_executable": "C:\\Windows\\explorer.exe",
  "parent_cmdline": "C:\\Windows\\explorer.exe"
}
```

## Design decisions

### Baseline

At startup the agent records the currently running processes without sending events for them. This prevents a large startup burst of false PROCESS_CREATE events.

### Process identity

The agent tracks `(PID, creation_time)` instead of PID alone. Windows can reuse a PID after a process exits, so creation time provides additional identity context.

### Polling

Phase 1 uses periodic process enumeration with a one-second interval. This keeps the implementation understandable for a prototype. A production Windows EDR should use event-driven telemetry such as ETW or native process-notification mechanisms to reduce the chance of missing short-lived processes.

### Error handling

Process information can disappear between enumeration and inspection, and Windows can deny access to some processes. The agent therefore handles NoSuchProcess, AccessDenied, and ZombieProcess.

### Current security boundary

Phase 1 intentionally runs locally on loopback over HTTP and does not authenticate agents. This is a development configuration, not a production security architecture.

## Testing

Run:

```powershell
python -m pytest -q
```

The test suite covers process identity, event construction, API validation, and event-store behavior.

## Known limitations

- Event storage is in memory and is lost when the server exits.
- Phase 1 has no network or file telemetry.
- There is no authentication or TLS in the local prototype.
- Polling may miss very short-lived processes.
- The process-tree endpoint is a latest-known snapshot rather than a full historical process-lifecycle database.
- The current agent is designed for prototyping, not production-grade anti-tamper protection.

## Roadmap

Phase 2 will build on this telemetry foundation by adding network and file telemetry, SHA-256 hashing, persistent storage, behavior-based detection, risk scoring, a dashboard, investigation workflows, response actions, and MITRE ATT&CK mapping.

## Educational / portfolio scope

This project is intended for cybersecurity learning, portfolio demonstration, and controlled lab experimentation. Test it only on systems you own or are authorized to monitor.
