from unittest.mock import patch

from agent.process_monitor import build_event, process_key


class DummyProcess:
    pid = 42

    def create_time(self):
        return 1234.5


def test_process_key_uses_pid_and_creation_time():
    proc = DummyProcess()
    assert process_key(proc) == (42, 1234.5)


def test_build_event_normalizes_process_data():
    process_info = {
        "pid": 101,
        "ppid": 99,
        "name": "notepad.exe",
        "username": "TEST\\user",
        "cmdline": ["notepad.exe"],
        "exe": r"C:\Windows\System32\notepad.exe",
        "create_time": 1234.5,
        "status": "running",
    }
    parent = {
        "parent_name": "explorer.exe",
        "parent_executable": r"C:\Windows\explorer.exe",
        "parent_cmdline": "explorer.exe",
    }

    with patch("agent.process_monitor.safe_process_details", return_value=process_info):
        with patch("agent.process_monitor.parent_details", return_value=parent):
            event = build_event(object())

    assert event["event_type"] == "PROCESS_CREATE"
    assert event["pid"] == 101
    assert event["ppid"] == 99
    assert event["process_name"] == "notepad.exe"
    assert event["parent_name"] == "explorer.exe"
    assert event["cmdline"] == "notepad.exe"
