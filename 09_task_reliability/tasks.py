import time

from billiard.exceptions import SoftTimeLimitExceeded

from celery_app import app
from state import (
    record_event,
    record_idempotent_payment,
    record_non_idempotent_payment,
)


@app.task(bind=True)
def non_idempotent_charge(self, business_key, customer_id, amount):
    payment = record_non_idempotent_payment(
        business_key=business_key,
        customer_id=customer_id,
        amount=amount,
        task_id=self.request.id,
    )

    return {
        **payment,
        "task_id": self.request.id,
        "kind": "non_idempotent",
    }


@app.task(bind=True, acks_late=True, task_reject_on_worker_lost=True)
def idempotent_charge(self, idempotency_key, customer_id, amount):
    payment = record_idempotent_payment(
        idempotency_key=idempotency_key,
        customer_id=customer_id,
        amount=amount,
        task_id=self.request.id,
    )

    return {
        **payment,
        "task_id": self.request.id,
        "kind": "idempotent",
    }


@app.task(bind=True)
def early_ack_job(self, label, seconds=30):
    record_event(label, self.request.id, "started", {"acks_late": False})
    time.sleep(seconds)
    record_event(label, self.request.id, "finished", {"acks_late": False})

    return {
        "label": label,
        "task_id": self.request.id,
        "acks_late": False,
        "finished": True,
    }


@app.task(bind=True, acks_late=True)
def late_ack_job(self, label, seconds=30):
    record_event(label, self.request.id, "started", {"acks_late": True})
    time.sleep(seconds)
    record_event(label, self.request.id, "finished", {"acks_late": True})

    return {
        "label": label,
        "task_id": self.request.id,
        "acks_late": True,
        "finished": True,
    }


@app.task(bind=True, acks_late=True, task_reject_on_worker_lost=True)
def reliable_late_ack_job(self, label, seconds=30):
    record_event(
        label,
        self.request.id,
        "started",
        {"acks_late": True, "task_reject_on_worker_lost": True},
    )
    time.sleep(seconds)
    record_event(
        label,
        self.request.id,
        "finished",
        {"acks_late": True, "task_reject_on_worker_lost": True},
    )

    return {
        "label": label,
        "task_id": self.request.id,
        "acks_late": True,
        "task_reject_on_worker_lost": True,
        "finished": True,
    }


@app.task(bind=True, soft_time_limit=3, time_limit=6)
def soft_limited_job(self, label, seconds=10):
    record_event(label, self.request.id, "started", {"soft_time_limit": 3})

    try:
        time.sleep(seconds)
    except SoftTimeLimitExceeded:
        record_event(label, self.request.id, "soft_time_limit_cleanup")
        raise

    record_event(label, self.request.id, "finished")
    return {"label": label, "task_id": self.request.id, "finished": True}


@app.task(bind=True, soft_time_limit=3, time_limit=5)
def hard_limited_job(self, label, seconds=10):
    record_event(label, self.request.id, "started", {"hard_time_limit": 5})

    try:
        time.sleep(seconds)
    except SoftTimeLimitExceeded:
        record_event(label, self.request.id, "soft_limit_seen_but_ignoring")
        while True:
            time.sleep(1)

    record_event(label, self.request.id, "finished")
    return {"label": label, "task_id": self.request.id, "finished": True}


@app.task(bind=True, acks_late=True, task_reject_on_worker_lost=True)
def graceful_long_job(self, label, seconds=20):
    record_event(label, self.request.id, "started", {"graceful_shutdown": True})

    for step in range(1, seconds + 1):
        time.sleep(1)
        if step % 5 == 0:
            record_event(label, self.request.id, "progress", {"step": step})

    record_event(label, self.request.id, "finished", {"graceful_shutdown": True})

    return {
        "label": label,
        "task_id": self.request.id,
        "seconds": seconds,
        "finished": True,
    }
