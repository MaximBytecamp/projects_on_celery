import logging

from celery import Task

from celery_app import app
from state import create_payment_once, next_attempt


logger = logging.getLogger(__name__)


class TemporaryExternalError(Exception):
    pass


class PermanentValidationError(Exception):
    pass


class LoggedFailureTask(Task):
    abstract = True

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(
            "task failed task_id=%s task_name=%s retries=%s exc=%r",
            task_id,
            self.name,
            self.request.retries,
            exc,
        )
        super().on_failure(exc, task_id, args, kwargs, einfo)


@app.task(bind=True, base=LoggedFailureTask, max_retries=3)
def manual_retry_task(self, operation_id, fail_times=2):
    attempt = next_attempt(operation_id)

    try:
        if attempt <= fail_times:
            raise TemporaryExternalError(
                f"temporary problem on attempt {attempt} for {operation_id}"
            )
    except TemporaryExternalError as exc:
        logger.warning(
            "manual retry operation_id=%s attempt=%s retry_number=%s",
            operation_id,
            attempt,
            self.request.retries,
        )
        raise self.retry(exc=exc, countdown=2)

    return {
        "operation_id": operation_id,
        "attempt": attempt,
        "task_id": self.request.id,
        "status": "success",
    }


@app.task(bind=True, base=LoggedFailureTask, max_retries=5)
def manual_backoff_task(self, operation_id, fail_times=3):
    attempt = next_attempt(operation_id)

    if attempt <= fail_times:
        countdown = min(2 ** self.request.retries, 30)
        logger.warning(
            "manual backoff operation_id=%s attempt=%s countdown=%s",
            operation_id,
            attempt,
            countdown,
        )
        raise self.retry(
            exc=TemporaryExternalError(f"attempt {attempt} failed"),
            countdown=countdown,
        )

    return {
        "operation_id": operation_id,
        "attempt": attempt,
        "task_id": self.request.id,
        "status": "success",
    }


@app.task(
    bind=True,
    base=LoggedFailureTask,
    autoretry_for=(TemporaryExternalError,),
    retry_kwargs={"max_retries": 5},
    retry_backoff=True,
    retry_backoff_max=30,
    retry_jitter=True,
)
def auto_retry_task(self, operation_id, fail_times=2):
    attempt = next_attempt(operation_id)

    if attempt <= fail_times:
        raise TemporaryExternalError(f"autoretry attempt {attempt} failed")

    return {
        "operation_id": operation_id,
        "attempt": attempt,
        "task_id": self.request.id,
        "status": "success",
    }


@app.task(bind=True, base=LoggedFailureTask, max_retries=3)
def handle_exceptions_task(self, operation_id, mode):
    attempt = next_attempt(operation_id)

    try:
        if mode == "temporary" and attempt <= 2:
            raise TemporaryExternalError("temporary service timeout")
        if mode == "permanent":
            raise PermanentValidationError("invalid input, retry will not help")
    except TemporaryExternalError as exc:
        raise self.retry(exc=exc, countdown=1)
    except PermanentValidationError:
        logger.exception("permanent error operation_id=%s", operation_id)
        raise

    return {
        "operation_id": operation_id,
        "mode": mode,
        "attempt": attempt,
        "task_id": self.request.id,
        "status": "success",
    }


@app.task(bind=True, base=LoggedFailureTask, max_retries=2)
def always_dead_task(self, operation_id):
    attempt = next_attempt(operation_id)

    raise self.retry(
        exc=TemporaryExternalError(
            f"{operation_id} is still unavailable on attempt {attempt}"
        ),
        countdown=1,
    )


@app.task(bind=True)
def charge_customer(self, idempotency_key, customer_id, amount):
    result = create_payment_once(
        idempotency_key=idempotency_key,
        customer_id=customer_id,
        amount=amount,
        task_id=self.request.id,
    )

    return {
        **result,
        "current_task_id": self.request.id,
    }
