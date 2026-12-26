from datetime import datetime, timezone
from threading import Lock
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="MiniEDR Phase 1")
events = []
events_lock = Lock()


class ProcessEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_type: Literal["PROCESS_CREATE"]
    timestamp: datetime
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


@app.get("/")
def root():
    return {
        "status": "running",
        "service": "MiniEDR Phase 1",
        "features": [
            "process telemetry",
            "parent process telemetry",
            "process tree",
            "validated event ingestion",
        ],
    }


@app.post("/events")
def receive_event(event: ProcessEvent):
    stored_event = event.model_dump(mode="json")
    stored_event["received_at"] = datetime.now(timezone.utc).isoformat()

    with events_lock:
        events.append(stored_event)

    print(
        f"[EVENT] {stored_event.get('event_type')} "
        f"| PID={stored_event.get('pid')} "
        f"| PPID={stored_event.get('ppid')} "
        f"| {stored_event.get('process_name')} "
        f"| Parent={stored_event.get('parent_name')}"
    )

    return {"status": "received"}


@app.get("/events")
def get_events():
    with events_lock:
        return list(events)


@app.get("/process-tree")
def get_process_tree():
    """Return the latest known process-create event for each PID."""
    with events_lock:
        snapshot = {}
        for event in events:
            pid = event.get("pid")
            if pid is not None:
                snapshot[pid] = event

    return list(snapshot.values())


@app.delete("/events")
def clear_events():
    with events_lock:
        events.clear()
    return {"status": "cleared"}
