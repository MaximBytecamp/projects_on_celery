from celery import Celery
from kombu import Exchange, Queue


task_exchange = Exchange("demo.routing", type="direct")

app = Celery(
    "queues_routing_demo",
    broker="pyamqp://guest:guest@localhost:5672//",
    backend="rpc://",
    include=["tasks"],
)

app.conf.update(
    accept_content=["json"],
    result_serializer="json",
    task_serializer="json",
    task_default_queue="default",
    task_default_exchange="demo.routing",
    task_default_exchange_type="direct",
    task_default_routing_key="task.default",
    task_queues=(
        Queue("default", task_exchange, routing_key="task.default"),
        Queue("light", task_exchange, routing_key="task.light"),
        Queue("heavy", task_exchange, routing_key="task.heavy"),
        Queue("notifications", task_exchange, routing_key="task.notification"),
        Queue(
            "critical",
            task_exchange,
            routing_key="task.critical",
            queue_arguments={"x-max-priority": 10},
        ),
    ),
    task_routes={
        "tasks.process_light_job": {
            "queue": "light",
            "exchange": "demo.routing",
            "routing_key": "task.light",
        },
        "tasks.process_heavy_job": {
            "queue": "heavy",
            "exchange": "demo.routing",
            "routing_key": "task.heavy",
        },
        "tasks.send_notification": {
            "queue": "notifications",
            "exchange": "demo.routing",
            "routing_key": "task.notification",
        },
        "tasks.process_critical_job": {
            "queue": "critical",
            "exchange": "demo.routing",
            "routing_key": "task.critical",
        },
    },
    task_track_started=True,
    timezone="Europe/Moscow",
    worker_prefetch_multiplier=1,
)
