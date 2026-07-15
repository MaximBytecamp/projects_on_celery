import os
from datetime import timedelta

from celery import Celery
from celery.schedules import crontab


app = Celery(
    "celery_beat_demo",
    broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1"),
    include=["tasks"],
)

app.conf.update(
    accept_content=["json"],
    result_serializer="json",
    task_serializer="json",
    task_track_started=True,
    result_expires=600,
    timezone="Europe/Moscow",
    enable_utc=True,
)

app.conf.beat_schedule = {
    "heartbeat-every-10-seconds": {
        "task": "tasks.heartbeat",
        "schedule": 10.0,
        "args": ("interval-10s",),
    },
    "cleanup-every-30-seconds": {
        "task": "tasks.cleanup_demo_files",
        "schedule": timedelta(seconds=30),
        "kwargs": {"folder": "tmp"},
    },
    "summary-every-minute": {
        "task": "tasks.create_minute_summary",
        "schedule": crontab(minute="*"),
    },
}
