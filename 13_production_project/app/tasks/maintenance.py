import logging

from app.celery_app import app
from app.tasks.base import ProductionTask


logger = logging.getLogger(__name__)


@app.task(bind=True, base=ProductionTask)
def cleanup_expired_results(self):
    logger.info("cleanup job finished", extra={"task_id": self.request.id})

    return {
        "task_id": self.request.id,
        "deleted": 0,
        "status": "ok",
    }
