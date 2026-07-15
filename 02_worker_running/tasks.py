import logging
import os
import threading
import time

from celery_app import app


logger = logging.getLogger(__name__)


@app.task(bind=True)
def slow_task(self, label, seconds=5):
    pid = os.getpid()
    thread = threading.current_thread()

    logger.info(
        "started %s task_id=%s pid=%s thread=%s",
        label,
        self.request.id,
        pid,
        thread.name,
    )

    time.sleep(seconds)

    logger.info(
        "finished %s task_id=%s pid=%s thread=%s",
        label,
        self.request.id,
        pid,
        thread.name,
    )

    return {
        "label": label,
        "seconds": seconds,
        "task_id": self.request.id,
        "pid": pid,
        "thread_name": thread.name,
        "thread_id": thread.ident,
    }
