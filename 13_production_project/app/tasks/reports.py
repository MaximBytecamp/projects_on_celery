import logging
import time

from app.celery_app import app
from app.tasks.base import ProductionTask


logger = logging.getLogger(__name__)


@app.task(bind=True, base=ProductionTask)
def build_sales_report(self, report_id, days=7):
    time.sleep(5)

    logger.info(
        "sales report built",
        extra={"task_id": self.request.id},
    )

    return {
        "task_id": self.request.id,
        "report_id": report_id,
        "days": days,
        "status": "ready",
    }


@app.task(bind=True, base=ProductionTask)
def refresh_report_cache(self):
    time.sleep(2)

    return {
        "task_id": self.request.id,
        "status": "cache refreshed",
    }
