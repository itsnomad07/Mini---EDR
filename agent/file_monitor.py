import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from .client import send_event
from .config import MONITORED_PATH


def sha256_file(path):
    digest = hashlib.sha256()

    try:
        with Path(path).open("rb") as file_handle:
            for chunk in iter(lambda: file_handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except (OSError, PermissionError):
        return None


def file_size(path):
    try:
        return Path(path).stat().st_size
    except (OSError, PermissionError):
        return None


def build_file_event(event_type, path, is_directory=False):
    path_obj = Path(path)
    can_hash = not is_directory and event_type != "FILE_DELETE"

    return {
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "path": str(path_obj),
        "is_directory": is_directory,
        "sha256": sha256_file(path_obj) if can_hash else None,
        "size": file_size(path_obj) if can_hash else None,
    }


class FileMonitorHandler(FileSystemEventHandler):
    def _send(self, event_type, event):
        telemetry = build_file_event(
            event_type,
            event.src_path,
            is_directory=event.is_directory,
        )
        print(
            f"[FILE] {event_type} | "
            f"{telemetry['path']} | SHA256={telemetry['sha256'] or 'n/a'}"
        )
        send_event(telemetry)

    def on_created(self, event):
        self._send("FILE_CREATE", event)

    def on_modified(self, event):
        self._send("FILE_MODIFY", event)

    def on_deleted(self, event):
        self._send("FILE_DELETE", event)


def monitor_files():
    MONITORED_PATH.mkdir(parents=True, exist_ok=True)

    print(f"File telemetry monitor started: {MONITORED_PATH}")

    handler = FileMonitorHandler()
    observer = Observer()
    observer.schedule(handler, str(MONITORED_PATH), recursive=True)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    finally:
        observer.join()


def main():
    monitor_files()


if __name__ == "__main__":
    main()
