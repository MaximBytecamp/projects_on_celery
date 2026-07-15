import logging
import time

from app.celery_app import app
from app.errors import IdempotencyConflictError, TemporaryExternalError
from app.services.idempotency import get_existing_result, reserve_key, store_result
from app.tasks.base import ProductionTask


logger = logging.getLogger(__name__)


@app.task(
    bind=True,
    base=ProductionTask,
    autoretry_for=(TemporaryExternalError,),
    retry_backoff=True,
    retry_backoff_max=120,
    retry_jitter=True,
    retry_kwargs={"max_retries": 7},
    acks_late=True,
    task_reject_on_worker_lost=True,
)
def charge_customer(
    self,
    idempotency_key,
    customer_id,
    amount,
    simulate_gateway_timeout=False,
):
    existing = get_existing_result(idempotency_key)
    if existing is not None:
        existing["duplicate"] = True
        existing["current_task_id"] = self.request.id
        return existing

    if not reserve_key(idempotency_key):
        raise IdempotencyConflictError(f"idempotency key is already reserved: {idempotency_key}")

    if simulate_gateway_timeout:
        raise TemporaryExternalError("payment gateway timeout")

    time.sleep(1)
    result = {
        "task_id": self.request.id,
        "idempotency_key": idempotency_key,
        "customer_id": customer_id,
        "amount": amount,
        "status": "charged",
        "duplicate": False,
    }
    store_result(idempotency_key, result)

    logger.info(
        "customer charged",
        extra={"task_id": self.request.id, "customer_id": customer_id},
    )

    return result
