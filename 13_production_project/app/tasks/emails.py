import logging
import time

from app.celery_app import app
from app.errors import TemporaryExternalError
from app.tasks.base import ProductionTask


logger = logging.getLogger(__name__)


@app.task(
    bind=True,
    base=ProductionTask,
    autoretry_for=(TemporaryExternalError,),
    retry_backoff=True,
    retry_backoff_max=60,
    retry_jitter=True,
    retry_kwargs={"max_retries": 5},
)
def send_welcome_email(self, customer_id, email, simulate_provider_error=False):
    if simulate_provider_error:
        raise TemporaryExternalError("email provider timeout")

    time.sleep(1)
    logger.info(
        "welcome email sent",
        extra={"task_id": self.request.id, "customer_id": customer_id},
    )

    return {
        "task_id": self.request.id,
        "customer_id": customer_id,
        "email": email,
        "status": "sent",
    }
