from datetime import datetime, timezone
from threading import Lock

from fastapi import FastAPI

app = FastAPI(title="MiniEDR Phase 1")
events = []
events_lock = Lock()


@app.get("/")
def root():
    return {
        "status": "running",
        "service": "MiniEDR Phase 1",
        "features": [
            "process telemetry",
            "parent process telemetry",
            "process tree",
        ],
    }


@app.post("/events")
def receive_event(event: dict):
    event["received_at"] = datetime.now(timezone.utc).isoformat()

    with events_lock:
        events.append(event)

    print(
        f"[EVENT] {event.get('event_type')} "
        f"| PID={event.get('pid')} "
        f"| PPID={event.get('ppid')} "
        f"| {event.get('process_name')} "
        f"| Parent={event.get('parent_name')}"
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
