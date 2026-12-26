# MiniEDR

**Lightweight Windows Endpoint Detection and Response (EDR) prototype**

MiniEDR is a placement-focused cybersecurity project developed incrementally. The current implementation is **Phase 2: endpoint process, network, and file telemetry**.

> Phase 2 expands the telemetry foundation. Behavioral detection and response are still planned for later phases.

## Current status

- [x] Phase 1 - Process telemetry
- [x] Phase 2 - Network telemetry
- [x] Phase 2 - File monitoring
- [x] Phase 2 - SHA-256 hashing
- [ ] Phase 3 - Detection engine
- [ ] Phase 3 - Risk scoring and alert correlation
- [ ] Phase 4 - Security dashboard
- [ ] Phase 5 - Investigation and response actions
- [ ] Phase 6 - MITRE ATT&CK mapping and hardening

## Architecture

```text
+--------------------------- Windows Endpoint ---------------------------+
|                                                                        |
|  +------------------- MiniEDR Agent --------------------------------+ |
|  |                                                                    | |
|  |  Process Monitor       Network Monitor       File Monitor          | |
|  |  PID/PPID              Connections            Create/Modify/Delete  | |
|  |  Command line          IP/ports               SHA-256               | |
|  +----------------------------+---------------------------------------+ |
|                               |                                        |
|                               | JSON / HTTP                            |
|                               v                                        |
|                      +--------------------+                            |
|                      | FastAPI Collector  |                            |
|                      |                    |                            |
|                      | /events            |                            |
|                      | /process-tree      |                            |
|                      | /network           |                            |
|                      | /files             |                            |
|                      +---------+----------+                            |
|                                |                                       |
|                                v                                       |
|                         In-memory event store                          |
+------------------------------------------------------------------------+
```

## Phase 2 data flow

```text
Endpoint activity
      |
      +--> Process creation
      |        |
      |        +--> PID/PPID, command line, executable, parent
      |
      +--> Network connection
      |        |
      |        +--> PID, process, protocol, local/remote IP and port
      |
      +--> File activity
               |
               +--> path, operation, size, SHA-256
      |
      v
Normalized telemetry event
      |
      v
HTTP POST /events
      |
      v
FastAPI collector
```

## Features

### Process telemetry

- Detects newly observed Windows processes.
- Creates an initial baseline.
- Uses **PID + process creation time** to reduce errors caused by PID reuse.
- Collects PID, PPID, process name, username, command line, executable path, creation time, process status, and parent process metadata.

### Network telemetry

- Polls active Windows internet connections through psutil.
- Records the process PID and process name when available.
- Records protocol, connection status, local address, and remote address.
- Reports newly observed remote connections rather than sending the full connection table every cycle.

### File telemetry

- Uses watchdog for Windows filesystem events.
- Monitors a configurable directory recursively.
- Detects FILE_CREATE, FILE_MODIFY, and FILE_DELETE.
- Calculates SHA-256 for regular files when the file is readable.
- Uses a safe default test directory: ~/MiniEDR_Test.

### Central API

- Validates telemetry with typed Pydantic models.
- POST /events accepts process, network, and file events.
- GET /events returns all events.
- GET /events?event_type=... filters by event type.
- GET /process-tree returns the latest process event per PID.
- GET /network returns network telemetry.
- GET /files returns file telemetry.
- DELETE /events clears in-memory events for development/testing.

## Project structure

```text
Mini---EDR/
|-- agent/
|   |-- __init__.py
|   |-- agent.py
|   |-- client.py
|   |-- config.py
|   |-- file_monitor.py
|   |-- network_monitor.py
|   |-- process_monitor.py
|-- server/
|   |-- main.py
|-- tests/
|   |-- test_api.py
|   |-- test_process_monitor.py
|   |-- test_phase2_telemetry.py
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

## Setup

Clone the repository:

```powershell
git clone https://github.com/itsnomad07/Mini---EDR.git
cd Mini---EDR
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

## Run Phase 2

### PowerShell 1 - API collector

```powershell
.\run_server.ps1
```

API:

```text
http://127.0.0.1:8000
```

Swagger UI:

```text
http://127.0.0.1:8000/docs
```

### PowerShell 2 - unified MiniEDR agent

```powershell
.\run_agent.ps1
```

The agent starts three monitors:

```text
Process monitor
Network monitor
File monitor
```

### PowerShell 3 - generate test activity

Create a process:

```powershell
notepad
```

Create the monitored directory and test file:

```powershell
New-Item -ItemType Directory -Force "$HOME\MiniEDR_Test"
Set-Content "$HOME\MiniEDR_Test\test.txt" "MiniEDR Phase 2"
Add-Content "$HOME\MiniEDR_Test\test.txt" "modified"
Remove-Item "$HOME\MiniEDR_Test\test.txt"
```

Generate network activity:

```powershell
curl.exe https://example.com
```

## API examples

All events:

```text
GET http://127.0.0.1:8000/events
```

Only network events:

```text
GET http://127.0.0.1:8000/events?event_type=NETWORK_CONNECTION
```

Network endpoint:

```text
GET http://127.0.0.1:8000/network
```

File endpoint:

```text
GET http://127.0.0.1:8000/files
```

Process-tree endpoint:

```text
GET http://127.0.0.1:8000/process-tree
```

## Example telemetry

### Network

```json
{
  "event_type": "NETWORK_CONNECTION",
  "timestamp": "2026-12-26T10:00:00+00:00",
  "pid": 1234,
  "process_name": "curl.exe",
  "protocol": "TCP",
  "status": "ESTABLISHED",
  "local_ip": "192.168.1.20",
  "local_port": 52110,
  "remote_ip": "93.184.216.34",
  "remote_port": 443
}
```

### File

```json
{
  "event_type": "FILE_CREATE",
  "timestamp": "2026-12-26T10:00:10+00:00",
  "path": "C:\\Users\\user\\MiniEDR_Test\\test.txt",
  "is_directory": false,
  "sha256": "..."
}
```

## Design decisions

### Why a configurable monitored directory?

Watching an entire Windows drive would create large amounts of noise and unnecessary I/O for a student project. Phase 2 therefore uses a dedicated test directory by default. The path can be changed through MINIEDR_MONITORED_PATH.

### Why SHA-256?

The hash gives the file a stable content identifier for later correlation with a reputation service or a local threat-intelligence set. Phase 2 only calculates the hash; it does not yet decide whether the hash is malicious.

### Why network polling?

As with Phase 1 process polling, the network monitor is intentionally simple. A production EDR would prefer lower-level/event-driven telemetry and stronger flow correlation.

### Current security boundary

The API still runs on 127.0.0.1 over HTTP for local development. There is no agent authentication or TLS yet.

## Testing

Run:

```powershell
python -m pytest -q
```

GitHub Actions also runs the test suite on Windows for pushes and pull requests.

## Known limitations

- Event storage is still in memory.
- Network polling can miss very short-lived connections.
- File monitoring is limited to the configured directory.
- File hashing can fail when a file is locked or inaccessible.
- There is no threat-intelligence lookup or malicious-hash decision yet.
- There is no detection engine or risk scoring yet.
- There is no authentication or TLS yet.
- Phase 2 is still a prototype rather than a production EDR.

## Next phase

Phase 3 will correlate process, network, and file telemetry into behavioral detections, risk scores, and security alerts.

## Educational / portfolio scope

This project is intended for cybersecurity learning, portfolio demonstration, and controlled lab experimentation. Test it only on systems you own or are authorized to monitor.