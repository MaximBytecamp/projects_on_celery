import json
from datetime import datetime, timezone
from pathlib import Path

from celery_app import app


EVENTS_FILE = Path("data/beat_events.jsonl")


def write_event(event, task_id, payload):
    EVENTS_FILE.parent.mkdir(parents=True, exist_ok=True)

    record = {
        "event": event,
        "task_id": task_id,
        "payload": payload,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    with EVENTS_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")

    return record


@app.task(bind=True)
def heartbeat(self, label):
    return write_event(
        event="heartbeat",
        task_id=self.request.id,
        payload={"label": label},
    )


@app.task(bind=True)
def cleanup_demo_files(self, folder):
    return write_event(
        event="cleanup",
        task_id=self.request.id,
        payload={"folder": folder, "deleted_files": 0},
    )


@app.task(bind=True)
def create_minute_summary(self):
    return write_event(
        event="minute_summary",
        task_id=self.request.id,
        payload={"status": "created"},
    )
