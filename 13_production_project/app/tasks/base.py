import logging

from celery import Task


logger = logging.getLogger(__name__)


class ProductionTask(Task):
    abstract = True

    def on_success(self, retval, task_id, args, kwargs):
        logger.info(
            "task succeeded",
            extra={"task_id": task_id, "task_name": self.name},
        )
        super().on_success(retval, task_id, args, kwargs)

    def on_retry(self, exc, task_id, args, kwargs, einfo):
        logger.warning(
            "task retry scheduled",
            extra={
                "task_id": task_id,
                "task_name": self.name,
                "error": repr(exc),
            },
        )
        super().on_retry(exc, task_id, args, kwargs, einfo)

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(
            "task failed",
            extra={
                "task_id": task_id,
                "task_name": self.name,
                "error": repr(exc),
            },
        )
        super().on_failure(exc, task_id, args, kwargs, einfo)
