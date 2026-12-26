from datetime import datetime, timezone
from threading import Lock
from typing import Annotated, Literal

from fastapi import FastAPI, Query
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="MiniEDR Phase 2")
events = []
events_lock = Lock()


class BaseEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_type: str
    timestamp: datetime


class ProcessCreateEvent(BaseEvent):
    event_type: Literal["PROCESS_CREATE"]

    pid: int = Field(ge=0)
    ppid: int | None = Field(default=None, ge=0)
    process_name: str
    username: str | None = None
    cmdline: str = ""
    executable: str | None = None
    create_time: float | None = None
    status: str | None = None
    parent_name: str | None = None
    parent_executable: str | None = None
    parent_cmdline: str | None = None


class NetworkConnectionEvent(BaseEvent):
    event_type: Literal["NETWORK_CONNECTION"]

    pid: int | None = Field(default=None, ge=0)
    process_name: str | None = None
    username: str | None = None
    protocol: Literal["TCP", "UDP"]
    status: str
    local_ip: str | None = None
    local_port: int | None = Field(default=None, ge=0, le=65535)
    remote_ip: str | None = None
    remote_port: int | None = Field(default=None, ge=0, le=65535)


class FileEvent(BaseEvent):
    event_type: Literal["FILE_CREATE", "FILE_MODIFY", "FILE_DELETE"]

    path: str
    is_directory: bool
    sha256: str | None = None
    size: int | None = Field(default=None, ge=0)


TelemetryEvent = Annotated[
    ProcessCreateEvent | NetworkConnectionEvent | FileEvent,
    Field(discriminator="event_type"),
]


@app.get("/")
def root():
    return {
        "status": "running",
        "service": "MiniEDR Phase 2",
        "features": [
            "process telemetry",
            "network telemetry",
            "file telemetry",
            "SHA-256 file hashing",
            "validated event ingestion",
        ],
    }


@app.post("/events")
def receive_event(event: TelemetryEvent):
    stored_event = event.model_dump(mode="json")
    stored_event["received_at"] = datetime.now(timezone.utc).isoformat()

    with events_lock:
        events.append(stored_event)

    print(
        f"[EVENT] {stored_event.get('event_type')} "
        f"| PID={stored_event.get('pid', 'n/a')} "
        f"| {stored_event.get('process_name', stored_event.get('path', 'unknown'))}"
    )

    return {"status": "received"}


@app.get("/events")
def get_events(
    event_type: str | None = Query(default=None),
):
    with events_lock:
        if event_type is None:
            return list(events)

        return [event for event in events if event.get("event_type") == event_type]


@app.get("/process-tree")
def get_process_tree():
    """Return the latest known process-create event for each PID."""
    with events_lock:
        snapshot = {}

        for event in events:
            if event.get("event_type") != "PROCESS_CREATE":
                continue

            pid = event.get("pid")
            if pid is not None:
                snapshot[pid] = event

    return list(snapshot.values())


@app.get("/network")
def get_network_events():
    with events_lock:
        return [
            event for event in events
            if event.get("event_type") == "NETWORK_CONNECTION"
        ]


@app.get("/files")
def get_file_events():
    with events_lock:
        return [
            event for event in events
            if event.get("event_type") in {
                "FILE_CREATE",
                "FILE_MODIFY",
                "FILE_DELETE",
            }
        ]


@app.delete("/events")
def clear_events():
    with events_lock:
        events.clear()

    return {"status": "cleared"}
