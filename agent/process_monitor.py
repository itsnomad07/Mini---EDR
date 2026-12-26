import time
from datetime import datetime, timezone

import psutil

from .client import send_event
from .config import SCAN_INTERVAL


def safe_process_details(proc):
    try:
        return proc.as_dict(
            attrs=[
                "pid",
                "ppid",
                "name",
                "username",
                "cmdline",
                "exe",
                "create_time",
                "status",
            ]
        )
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
        return None


def parent_details(proc):
    try:
        parent = proc.parent()
        if parent is None:
            return {
                "parent_name": None,
                "parent_executable": None,
                "parent_cmdline": None,
            }

        info = safe_process_details(parent)
        if not info:
            return {
                "parent_name": None,
                "parent_executable": None,
                "parent_cmdline": None,
            }

        return {
            "parent_name": info.get("name"),
            "parent_executable": info.get("exe"),
            "parent_cmdline": " ".join(info.get("cmdline") or []),
        }
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
        return {
            "parent_name": None,
            "parent_executable": None,
            "parent_cmdline": None,
        }


def build_event(proc):
    info = safe_process_details(proc)
    if not info:
        return None

    parent = parent_details(proc)

    return {
        "event_type": "PROCESS_CREATE",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "pid": info.get("pid"),
        "ppid": info.get("ppid"),
        "process_name": info.get("name") or "unknown",
        "username": info.get("username"),
        "cmdline": " ".join(info.get("cmdline") or []),
        "executable": info.get("exe"),
        "create_time": info.get("create_time"),
        "status": info.get("status"),
        "parent_name": parent["parent_name"],
        "parent_executable": parent["parent_executable"],
        "parent_cmdline": parent["parent_cmdline"],
    }


def process_key(proc):
    """Use PID + creation time so a reused Windows PID is a new identity."""
    try:
        create_time = proc.create_time()
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
        create_time = None
    return proc.pid, create_time


def monitor_processes():
    print("Process telemetry monitor started.")

    known_processes = set()
    first_scan = True

    while True:
        current = {}

        for proc in psutil.process_iter():
            try:
                current[process_key(proc)] = proc
            except Exception:
                continue

        current_keys = set(current)

        if first_scan:
            known_processes = current_keys
            first_scan = False
            print(f"[INFO] Process baseline: {len(known_processes)} processes.")
        else:
            new_keys = current_keys - known_processes

            for key in sorted(new_keys, key=lambda item: item[0]):
                event = build_event(current[key])
                if event:
                    print(
                        f"[PROCESS] {event['process_name']} "
                        f"| PID={event['pid']} "
                        f"| PPID={event['ppid']} "
                        f"| PARENT={event['parent_name'] or 'unknown'}"
                    )
                    send_event(event)

            known_processes = current_keys

        time.sleep(SCAN_INTERVAL)


def main():
    monitor_processes()


if __name__ == "__main__":
    main()
