import json

import redis

from app.config import get_settings


def redis_client():
    settings = get_settings()
    return redis.Redis.from_url(settings.idempotency_redis_url, decode_responses=True)


def get_existing_result(key):
    value = redis_client().get(f"idempotency:{key}:result")
    if value is None:
        return None
    return json.loads(value)


def reserve_key(key, ttl_seconds=86400):
    return redis_client().set(f"idempotency:{key}:lock", "reserved", nx=True, ex=ttl_seconds)


def store_result(key, result, ttl_seconds=86400):
    redis_client().set(
        f"idempotency:{key}:result",
        json.dumps(result),
        ex=ttl_seconds,
    )
