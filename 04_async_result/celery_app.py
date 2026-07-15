from celery import Celery


app = Celery(
    "async_result_demo",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/1",
    include=["tasks"],
)

app.conf.update(
    accept_content=["json"],
    result_serializer="json",
    task_serializer="json",
    task_track_started=True,
    result_expires=300,
    timezone="Europe/Moscow",
)
