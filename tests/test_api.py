from fastapi.testclient import TestClient

from server.main import app, events


client = TestClient(app)


def setup_function():
    events.clear()


def test_health_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_valid_process_event_is_accepted():
    payload = {
        "event_type": "PROCESS_CREATE",
        "timestamp": "2026-11-18T10:00:00+00:00",
        "pid": 100,
        "ppid": 1,
        "process_name": "notepad.exe",
        "username": "TEST\\user",
        "cmdline": "notepad.exe",
        "executable": r"C:\Windows\System32\notepad.exe",
        "create_time": 1763460000.0,
        "status": "running",
        "parent_name": "explorer.exe",
        "parent_executable": r"C:\Windows\explorer.exe",
        "parent_cmdline": "explorer.exe",
    }

    response = client.post("/events", json=payload)

    assert response.status_code == 200
    assert response.json()["status"] == "received"

    stored = client.get("/events").json()[0]
    assert stored["pid"] == 100
    assert "received_at" in stored


def test_invalid_event_type_is_rejected():
    payload = {
        "event_type": "NOT_A_PROCESS_EVENT",
        "timestamp": "2026-11-18T10:00:00+00:00",
        "pid": 100,
        "ppid": 1,
        "process_name": "notepad.exe",
    }

    response = client.post("/events", json=payload)
    assert response.status_code == 422
