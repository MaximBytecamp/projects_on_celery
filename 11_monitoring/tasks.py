import os
import time

from celery_app import app


@app.task(bind=True)
def quick_task(self, value):
    return {
        "task_id": self.request.id,
        "kind": "quick",
        "value": value,
        "result": value * 2,
        "worker_pid": os.getpid(),
    }


@app.task(bind=True)
def slow_task(self, value, seconds=5):
    time.sleep(seconds)

    return {
        "task_id": self.request.id,
        "kind": "slow",
        "value": value,
        "seconds": seconds,
        "worker_pid": os.getpid(),
    }


@app.task(bind=True)
def flaky_task(self, value, should_fail=False):
    if should_fail:
        raise ValueError(f"intentional monitoring failure for value={value}")

    return {
        "task_id": self.request.id,
        "kind": "flaky",
        "value": value,
        "status": "ok",
        "worker_pid": os.getpid(),
    }
