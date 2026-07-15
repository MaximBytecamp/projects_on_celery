import time

from celery_app import app


@app.task
def slow_add(left, right):
    return left + right


@app.task(bind=True)
def wait_and_return(self, value, seconds=5):
    time.sleep(seconds)

    return {
        "task_id": self.request.id,
        "value": value,
        "seconds": seconds,
    }


@app.task
def fail_task(reason):
    raise ValueError(f"Task failed: {reason}")
