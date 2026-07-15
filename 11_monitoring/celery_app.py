from celery import Celery
from kombu import Queue


app = Celery(
    "monitoring_demo",
    broker="redis://redis:6379/0",
    backend="redis://redis:6379/1",
    include=["tasks"],
)

app.conf.update(
    accept_content=["json"],
    result_serializer="json",
    task_serializer="json",
    task_track_started=True,
    result_expires=3600,
    timezone="Europe/Moscow",
    worker_prefetch_multiplier=1,
    task_queues=(
        Queue("default"),
        Queue("slow"),
        Queue("errors"),
    ),
    task_default_queue="default",
    task_routes={
        "tasks.slow_task": {"queue": "slow"},
        "tasks.flaky_task": {"queue": "errors"},
    },
)
