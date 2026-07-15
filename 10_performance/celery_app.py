import os

from celery import Celery


def csv_env(name, default):
    value = os.getenv(name, default)
    return [item.strip() for item in value.split(",") if item.strip()]


app = Celery(
    "performance_demo",
    broker=os.getenv("BROKER_URL", "redis://localhost:6379/0"),
    backend=os.getenv("RESULT_BACKEND", "redis://localhost:6379/1"),
    include=["tasks"],
)

app.conf.update(
    accept_content=csv_env("ACCEPT_CONTENT", "json"),
    result_serializer=os.getenv("RESULT_SERIALIZER", "json"),
    task_serializer=os.getenv("TASK_SERIALIZER", "json"),
    task_track_started=True,
    result_expires=int(os.getenv("RESULT_EXPIRES", "600")),
    timezone="Europe/Moscow",
    worker_prefetch_multiplier=int(os.getenv("WORKER_PREFETCH_MULTIPLIER", "4")),
)
