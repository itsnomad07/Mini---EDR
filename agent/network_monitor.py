import socket
import time
from datetime import datetime, timezone

import psutil

from .client import send_event
from .config import NETWORK_INTERVAL


def connection_key(conn):
    """Return a stable key for a network connection snapshot."""
    local = (conn.laddr.ip, conn.laddr.port) if conn.laddr else None

    if conn.raddr:
        remote = (conn.raddr.ip, conn.raddr.port)
    else:
        remote = None

    return conn.pid, conn.type, local, remote, conn.status


def build_network_event(conn):
    local_ip = None
    local_port = None
    remote_ip = None
    remote_port = None

    if conn.laddr:
        local_ip = conn.laddr.ip
        local_port = conn.laddr.port

    if conn.raddr:
        remote_ip = conn.raddr.ip
        remote_port = conn.raddr.port

    process_name = None
    username = None
    if conn.pid:
        try:
            proc = psutil.Process(conn.pid)
            process_name = proc.name()
            username = proc.username()
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass

    return {
        "event_type": "NETWORK_CONNECTION",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "pid": conn.pid,
        "process_name": process_name,
        "username": username,
        "protocol": "TCP" if conn.type == socket.SOCK_STREAM else "UDP",
        "status": conn.status,
        "local_ip": local_ip,
        "local_port": local_port,
        "remote_ip": remote_ip,
        "remote_port": remote_port,
    }


def monitor_network():
    print("Network telemetry monitor started.")

    known_connections = set()

    while True:
        current_connections = {}

        try:
            for conn in psutil.net_connections(kind="inet"):
                key = connection_key(conn)
                current_connections[key] = conn
        except psutil.AccessDenied:
            print("[WARN] Network connection enumeration requires additional privileges.")
        except psutil.Error as exc:
            print(f"[WARN] Network enumeration failed: {exc}")

        current_keys = set(current_connections)
        new_keys = current_keys - known_connections

        for key in new_keys:
            event = build_network_event(current_connections[key])

            # Ignore connections with no remote endpoint because they provide
            # little network-flow value for the current Phase 2 telemetry.
            if event["remote_ip"] is None:
                continue

            print(
                f"[NETWORK] {event['process_name'] or 'unknown'} "
                f"| PID={event['pid']} "
                f"| {event['local_ip']}:{event['local_port']} -> "
                f"{event['remote_ip']}:{event['remote_port']}"
            )
            send_event(event)

        known_connections = current_keys
        time.sleep(NETWORK_INTERVAL)


def main():
    monitor_network()


if __name__ == "__main__":
    main()
