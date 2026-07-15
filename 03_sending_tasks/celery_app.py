from celery import Celery
from kombu import Exchange, Queue


task_exchange = Exchange("demo.tasks", type="direct")

app = Celery(
    "sending_tasks_demo",
    broker="pyamqp://guest:guest@localhost:5672//",
    backend="rpc://",
    include=["tasks"],
)

app.conf.update(
    accept_content=["json"],
    result_serializer="json",
    task_serializer="json",
    task_default_queue="default",
    task_default_exchange="demo.tasks",
    task_default_exchange_type="direct",
    task_default_routing_key="task.default",
    task_queues=(
        Queue("default", task_exchange, routing_key="task.default"),
        Queue("emails", task_exchange, routing_key="task.email"),
        Queue(
            "reports",
            task_exchange,
            routing_key="task.report",
            queue_arguments={"x-max-priority": 10},
        ),
    ),
    task_routes={
        "tasks.send_email": {
            "queue": "emails",
            "exchange": "demo.tasks",
            "routing_key": "task.email",
        },
        "tasks.build_report": {
            "queue": "reports",
            "exchange": "demo.tasks",
            "routing_key": "task.report",
        },
    },
    task_track_started=True,
    timezone="Europe/Moscow",
)
