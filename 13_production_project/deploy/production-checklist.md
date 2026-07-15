# Production Checklist

## Configuration

- All broker, backend and secret values come from environment variables.
- `.env` files are not committed with real credentials.
- Celery uses JSON serialization, not Pickle.
- `result_expires` is configured.
- Time limits are configured for task classes that can hang.

## Queues

- Fast tasks and heavy tasks use separate queues.
- Payment or other sensitive tasks use a dedicated worker pool.
- Long tasks use `worker_prefetch_multiplier=1`.
- Beat has exactly one active instance.

## Reliability

- Tasks that use `acks_late=True` are idempotent.
- External API calls have client-side timeouts.
- Retries use exponential backoff and jitter.
- Business validation errors are not retried blindly.
- Dead-letter handling is planned for tasks that exhaust retries.

## Observability

- Workers emit structured logs with `task_id`.
- Flower or another Celery event monitor is available.
- Broker queue length is monitored.
- Failed task rate is monitored.
- Retry rate is monitored.
- Runtime and latency percentiles are monitored.
- Alerts exist for offline workers and growing queues.

## Security

- Broker credentials are not default `guest/guest` in production.
- Broker and backend traffic use TLS when crossing hosts.
- Pickle is disabled.
- Logs do not include tokens, passwords or full payment data.
- Containers do not run as root.
- Network access to broker/backend is restricted.

## Scaling

- Worker services can be scaled independently by queue.
- CPU-heavy workers have lower concurrency.
- I/O-heavy workers can use higher concurrency or threads/gevent when appropriate.
- Resource limits are configured at orchestrator level.
- Deployments stop workers gracefully before killing containers.
