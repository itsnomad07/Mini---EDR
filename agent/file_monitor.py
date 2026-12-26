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


def build_file_event(event_type, path):
    path_obj = Path(path)
    is_file = path_obj.is_file()

    return {
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "path": str(path_obj),
        "is_directory": not is_file,
        "sha256": sha256_file(path_obj) if is_file else None,
        "size": path_obj.stat().st_size if is_file else None,
    }


class FileMonitorHandler(FileSystemEventHandler):
    def _send(self, event_type, path):
        event = build_file_event(event_type, path)
        print(
            f"[FILE] {event_type} | "
            f"{event['path']} | SHA256={event['sha256'] or 'n/a'}"
        )
        send_event(event)

    def on_created(self, event):
        self._send("FILE_CREATE", event.src_path)

    def on_modified(self, event):
        self._send("FILE_MODIFY", event.src_path)

    def on_deleted(self, event):
        self._send("FILE_DELETE", event.src_path)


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
