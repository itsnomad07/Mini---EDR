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


def test_network_event_is_accepted_and_filterable():
    payload = {
        "event_type": "NETWORK_CONNECTION",
        "timestamp": "2026-11-18T10:00:00+00:00",
        "pid": 100,
        "process_name": "python.exe",
        "username": "TEST\\user",
        "protocol": "TCP",
        "status": "ESTABLISHED",
        "local_ip": "127.0.0.1",
        "local_port": 50000,
        "remote_ip": "8.8.8.8",
        "remote_port": 443,
    }

    response = client.post("/events", json=payload)
    assert response.status_code == 200

    network = client.get("/network")
    assert network.status_code == 200
    assert network.json()[0]["remote_ip"] == "8.8.8.8"


def test_file_event_is_accepted_and_filterable():
    payload = {
        "event_type": "FILE_CREATE",
        "timestamp": "2026-11-18T10:00:00+00:00",
        "path": r"C:\MiniEDR_Test\sample.txt",
        "is_directory": False,
        "sha256": "a" * 64,
        "size": 12,
    }

    response = client.post("/events", json=payload)
    assert response.status_code == 200

    files = client.get("/files")
    assert files.status_code == 200
    assert files.json()[0]["sha256"] == "a" * 64


def test_event_type_filter():
    client.post(
        "/events",
        json={
            "event_type": "NETWORK_CONNECTION",
            "timestamp": "2026-11-18T10:00:00+00:00",
            "protocol": "TCP",
            "status": "ESTABLISHED",
            "remote_ip": "1.1.1.1",
            "remote_port": 443,
        },
    )

    client.post(
        "/events",
        json={
            "event_type": "FILE_DELETE",
            "timestamp": "2026-11-18T10:00:01+00:00",
            "path": r"C:\MiniEDR_Test\sample.txt",
            "is_directory": False,
        },
    )

    response = client.get("/events", params={"event_type": "FILE_DELETE"})
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["event_type"] == "FILE_DELETE"


def test_invalid_event_is_rejected():
    payload = {
        "event_type": "NOT_A_SUPPORTED_EVENT",
        "timestamp": "2026-11-18T10:00:00+00:00",
    }

    response = client.post("/events", json=payload)
    assert response.status_code == 422
