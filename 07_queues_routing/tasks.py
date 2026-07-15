import os
import threading
import time

from celery_app import app


def task_context(task):
    return {
        "task_id": task.request.id,
        "task_name": task.name,
        "delivery_info": task.request.delivery_info,
        "worker_pid": os.getpid(),
        "thread_name": threading.current_thread().name,
    }


@app.task(bind=True)
def process_light_job(self, job_id, seconds=1):
    time.sleep(seconds)

    return {
        "job_id": job_id,
        "kind": "light",
        "seconds": seconds,
        **task_context(self),
    }


@app.task(bind=True)
def process_heavy_job(self, job_id, seconds=5):
    time.sleep(seconds)

    return {
        "job_id": job_id,
        "kind": "heavy",
        "seconds": seconds,
        **task_context(self),
    }


@app.task(bind=True)
def send_notification(self, email, subject):
    time.sleep(1)

    return {
        "email": email,
        "subject": subject,
        "kind": "notification",
        **task_context(self),
    }


@app.task(bind=True)
def process_critical_job(self, job_id, seconds=1):
    time.sleep(seconds)

    return {
        "job_id": job_id,
        "kind": "critical",
        "seconds": seconds,
        **task_context(self),
    }
