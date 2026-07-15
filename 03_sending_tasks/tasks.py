import logging
import time

from celery_app import app


logger = logging.getLogger(__name__)


def request_snapshot(task):
    return {
        "task_id": task.request.id,
        "task_name": task.name,
        "args": task.request.args,
        "kwargs": task.request.kwargs,
        "delivery_info": task.request.delivery_info,
    }


@app.task(bind=True)
def echo_arguments(self, title, **kwargs):
    logger.info("echo_arguments title=%s kwargs=%s", title, kwargs)

    return {
        "title": title,
        "received_kwargs": kwargs,
        **request_snapshot(self),
    }


@app.task(bind=True)
def send_email(self, email, subject):
    logger.info("send_email email=%s subject=%s", email, subject)

    return {
        "email": email,
        "subject": subject,
        "status": "sent",
        **request_snapshot(self),
    }


@app.task(bind=True)
def build_report(self, report_id, seconds=2):
    logger.info("build_report report_id=%s", report_id)
    time.sleep(seconds)

    return {
        "report_id": report_id,
        "seconds": seconds,
        "status": "ready",
        **request_snapshot(self),
    }
