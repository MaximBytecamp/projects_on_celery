from datetime import timedelta

from celery import Celery
from kombu import Exchange, Queue

from app.config import get_settings
from app.logging_config import configure_logging


settings = get_settings()
configure_logging(settings.log_level)

task_exchange = Exchange("production.tasks", type="direct")

app = Celery(
    "production_project",
    broker=settings.broker_url,
    backend=settings.result_backend,
    include=[
        "app.tasks.emails",
        "app.tasks.maintenance",
        "app.tasks.payments",
        "app.tasks.reports",
    ],
)

app.conf.update(
    accept_content=["json"],
    result_serializer="json",
    task_serializer="json",
    task_track_started=True,
    result_expires=settings.result_expires,
    timezone=settings.timezone,
    worker_prefetch_multiplier=settings.worker_prefetch_multiplier,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_soft_time_limit=settings.task_soft_time_limit,
    task_time_limit=settings.task_time_limit,
    task_default_queue="default",
    task_default_exchange="production.tasks",
    task_default_exchange_type="direct",
    task_default_routing_key="task.default",
    task_queues=(
        Queue("default", task_exchange, routing_key="task.default"),
        Queue("emails", task_exchange, routing_key="task.email"),
        Queue("payments", task_exchange, routing_key="task.payment"),
        Queue("reports", task_exchange, routing_key="task.report"),
        Queue("scheduled", task_exchange, routing_key="task.scheduled"),
    ),
    task_routes={
        "app.tasks.emails.*": {
            "queue": "emails",
            "exchange": "production.tasks",
            "routing_key": "task.email",
        },
        "app.tasks.payments.*": {
            "queue": "payments",
            "exchange": "production.tasks",
            "routing_key": "task.payment",
        },
        "app.tasks.reports.*": {
            "queue": "reports",
            "exchange": "production.tasks",
            "routing_key": "task.report",
        },
        "app.tasks.maintenance.*": {
            "queue": "scheduled",
            "exchange": "production.tasks",
            "routing_key": "task.scheduled",
        },
    },
)

app.conf.beat_schedule = {
    "cleanup-expired-results-every-hour": {
        "task": "app.tasks.maintenance.cleanup_expired_results",
        "schedule": timedelta(hours=1),
    },
    "refresh-report-cache-every-5-minutes": {
        "task": "app.tasks.reports.refresh_report_cache",
        "schedule": timedelta(minutes=5),
    },
}
