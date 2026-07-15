import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    app_env: str
    log_level: str
    broker_url: str
    result_backend: str
    idempotency_redis_url: str
    timezone: str
    worker_prefetch_multiplier: int
    result_expires: int
    task_soft_time_limit: int
    task_time_limit: int


def int_env(name, default):
    return int(os.getenv(name, default))


@lru_cache
def get_settings():
    return Settings(
        app_env=os.getenv("APP_ENV", "local"),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        broker_url=os.getenv("BROKER_URL", "pyamqp://app:app-password@localhost:5672//"),
        result_backend=os.getenv("RESULT_BACKEND", "redis://localhost:6379/1"),
        idempotency_redis_url=os.getenv(
            "IDEMPOTENCY_REDIS_URL",
            "redis://localhost:6379/2",
        ),
        timezone=os.getenv("CELERY_TIMEZONE", "Europe/Moscow"),
        worker_prefetch_multiplier=int_env("CELERY_WORKER_PREFETCH_MULTIPLIER", "1"),
        result_expires=int_env("CELERY_RESULT_EXPIRES", "3600"),
        task_soft_time_limit=int_env("CELERY_TASK_SOFT_TIME_LIMIT", "30"),
        task_time_limit=int_env("CELERY_TASK_TIME_LIMIT", "60"),
    )
