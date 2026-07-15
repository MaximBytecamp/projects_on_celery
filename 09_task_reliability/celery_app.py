import os

from celery import Celery


BROKERS = {
    "rabbitmq": {
        "broker": "pyamqp://guest:guest@localhost:5672//",
        "backend": "rpc://",
    },
    "redis": {
        "broker": "redis://localhost:6379/0",
        "backend": "redis://localhost:6379/1",
    },
}

broker_name = os.getenv("CELERY_BROKER", "rabbitmq").lower()

if broker_name not in BROKERS:
    choices = ", ".join(BROKERS)
    raise ValueError(f"Unknown CELERY_BROKER={broker_name!r}. Choose: {choices}")

broker_settings = BROKERS[broker_name]

app = Celery(
    "task_reliability_demo",
    broker=os.getenv("CELERY_BROKER_URL", broker_settings["broker"]),
    backend=os.getenv("CELERY_RESULT_BACKEND", broker_settings["backend"]),
    include=["tasks"],
)

settings = dict(
    accept_content=["json"],
    result_serializer="json",
    task_serializer="json",
    task_track_started=True,
    timezone="Europe/Moscow",
    worker_prefetch_multiplier=1,
)

if broker_name == "redis":
    settings["broker_transport_options"] = {
        "visibility_timeout": int(os.getenv("VISIBILITY_TIMEOUT", "3600")),
    }

app.conf.update(**settings)
