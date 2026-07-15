import os
from datetime import timedelta

from celery import Celery
from celery.schedules import crontab
from kombu import Queue


def csv_env(name, default):
    value = os.getenv(name, default)
    return [item.strip() for item in value.split(",") if item.strip()]


app = Celery(
    "deploy_celery_demo",
    broker=os.getenv("BROKER_URL", "redis://localhost:6379/0"),
    backend=os.getenv("RESULT_BACKEND", "redis://localhost:6379/1"),
    include=["tasks"],
)

app.conf.update(
    accept_content=csv_env("CELERY_ACCEPT_CONTENT", "json"),
    result_serializer=os.getenv("CELERY_RESULT_SERIALIZER", "json"),
    task_serializer=os.getenv("CELERY_TASK_SERIALIZER", "json"),
    task_track_started=True,
    result_expires=int(os.getenv("CELERY_RESULT_EXPIRES", "3600")),
    timezone=os.getenv("CELERY_TIMEZONE", "Europe/Moscow"),
    worker_prefetch_multiplier=int(os.getenv("CELERY_WORKER_PREFETCH_MULTIPLIER", "1")),
    task_acks_late=os.getenv("CELERY_TASK_ACKS_LATE", "true").lower() == "true",
    task_reject_on_worker_lost=(
        os.getenv("CELERY_TASK_REJECT_ON_WORKER_LOST", "true").lower() == "true"
    ),
    task_soft_time_limit=int(os.getenv("CELERY_TASK_SOFT_TIME_LIMIT", "30")),
    task_time_limit=int(os.getenv("CELERY_TASK_TIME_LIMIT", "60")),
    task_default_queue="default",
    task_queues=(
        Queue("default"),
        Queue("scheduled"),
    ),
    task_routes={
        "tasks.scheduled_heartbeat": {"queue": "scheduled"},
        "tasks.daily_cleanup": {"queue": "scheduled"},
    },
)

app.conf.beat_schedule = {
    "heartbeat-every-20-seconds": {
        "task": "tasks.scheduled_heartbeat",
        "schedule": timedelta(seconds=20),
    },
    "daily-cleanup-demo": {
        "task": "tasks.daily_cleanup",
        "schedule": crontab(hour=3, minute=0),
    },
}
