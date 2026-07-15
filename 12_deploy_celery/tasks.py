import os
import time
from datetime import datetime, timezone

from celery_app import app


@app.task(bind=True)
def process_order(self, order_id, amount):
    time.sleep(1)

    return {
        "task_id": self.request.id,
        "order_id": order_id,
        "amount": amount,
        "status": "processed",
        "worker_pid": os.getpid(),
    }


@app.task(bind=True)
def scheduled_heartbeat(self):
    return {
        "task_id": self.request.id,
        "status": "ok",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "worker_pid": os.getpid(),
    }


@app.task(bind=True)
def daily_cleanup(self):
    return {
        "task_id": self.request.id,
        "deleted_items": 0,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "worker_pid": os.getpid(),
    }
