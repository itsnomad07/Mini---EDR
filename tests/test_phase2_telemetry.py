from pathlib import Path

from agent.file_monitor import build_file_event, sha256_file
from agent.network_monitor import build_network_event, connection_key


def test_sha256_file(tmp_path: Path):
    target = tmp_path / "sample.txt"
    target.write_text("hello", encoding="utf-8")

    assert sha256_file(target) == (
        "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
    )


def test_file_event_contains_hash(tmp_path: Path):
    target = tmp_path / "sample.txt"
    target.write_text("hello", encoding="utf-8")

    event = build_file_event("FILE_CREATE", target, is_directory=False)

    assert event["event_type"] == "FILE_CREATE"
    assert event["path"] == str(target)
    assert event["is_directory"] is False
    assert event["sha256"] == (
        "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
    )


def test_network_event_contains_remote_endpoint():
    class Address:
        def __init__(self, ip, port):
            self.ip = ip
            self.port = port

    class Connection:
        pid = 123
        type = 1
        status = "ESTABLISHED"
        laddr = Address("127.0.0.1", 50000)
        raddr = Address("8.8.8.8", 443)

    event = build_network_event(Connection())

    assert event["event_type"] == "NETWORK_CONNECTION"
    assert event["remote_ip"] == "8.8.8.8"
    assert event["remote_port"] == 443
    assert event["protocol"] == "TCP"


def test_connection_key_changes_with_remote_port():
    class Address:
        def __init__(self, ip, port):
            self.ip = ip
            self.port = port

    class Connection:
        pid = 123
        type = 1
        status = "ESTABLISHED"
        laddr = Address("127.0.0.1", 50000)
        raddr = Address("8.8.8.8", 443)

    first = connection_key(Connection())

    Connection.raddr = Address("8.8.8.8", 8443)
    second = connection_key(Connection())

    assert first != second
