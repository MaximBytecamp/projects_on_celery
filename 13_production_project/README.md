# 13. Celery в реальном production-проекте

Скелет production-проекта с Celery:

- структура проекта;
- отдельный модуль задач;
- конфиги;
- логирование;
- обработка ошибок;
- мониторинг;
- retry-политики;
- разделение очередей;
- безопасность;
- масштабирование worker.

## Структура проекта

```text
13_production_project/
  app/
    celery_app.py
    config.py
    errors.py
    logging_config.py
    services/
      idempotency.py
    tasks/
      base.py
      emails.py
      maintenance.py
      payments.py
      reports.py
  deploy/
    production-checklist.md
  scripts/
    send_demo.py
  docker-compose.yml
  Dockerfile
  .env.example
```

Главная идея: Celery-приложение и задачи живут внутри обычного приложения, а не в одном большом `tasks.py`.

## Запуск

```bash
cd 13_production_project
docker compose up --build -d
```

Для своих значений можно создать `.env`:

```bash
cp .env.example .env
```

Отправить демонстрационные задачи:

```bash
docker compose run --rm client python scripts/send_demo.py --wait
```

Посмотреть логи:

```bash
docker compose logs -f worker-default
docker compose logs -f worker-payments
docker compose logs -f worker-reports
docker compose logs -f beat
```

## Отдельный модуль задач

Задачи разделены по доменам:

- `app.tasks.emails` - email и уведомления;
- `app.tasks.payments` - платежи и идемпотентность;
- `app.tasks.reports` - тяжелые отчеты;
- `app.tasks.maintenance` - периодическое обслуживание.

Так проще владеть кодом, тестировать домены и подключать отдельные очереди.

## Конфиги

Все runtime-настройки читаются из env в [app/config.py](./app/config.py):

```python
BROKER_URL
RESULT_BACKEND
IDEMPOTENCY_REDIS_URL
CELERY_WORKER_PREFETCH_MULTIPLIER
CELERY_TASK_SOFT_TIME_LIMIT
CELERY_TASK_TIME_LIMIT
```

Production-правило: секреты и адреса инфраструктуры не хардкодятся в коде.

## Логирование

[app/logging_config.py](./app/logging_config.py) настраивает JSON-логи в stdout.

В задачах используется обычный `logging`:

```python
logger.info("email sent", extra={"task_id": self.request.id})
```

Для контейнеров stdout/stderr - нормальный способ отдавать логи дальше в Loki, ELK/OpenSearch, Datadog, CloudWatch или другой стек.

## Обработка ошибок

В [app/errors.py](./app/errors.py) ошибки разделены на временные и бизнесовые:

- `TemporaryExternalError` - можно retry;
- `BusinessRuleError` - retry обычно не поможет;
- `IdempotencyConflictError` - конфликт ключа идемпотентности.

Base task [app/tasks/base.py](./app/tasks/base.py) централизованно логирует:

- успешное выполнение;
- retry;
- failure.

## Retry-политики

Временные ошибки повторяются:

```python
@app.task(
    bind=True,
    base=ProductionTask,
    autoretry_for=(TemporaryExternalError,),
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={"max_retries": 5},
)
```

Для внешних API обычно нужны:

- `autoretry_for`;
- `retry_backoff`;
- `retry_jitter`;
- `max_retries`;
- таймауты на HTTP/DB-клиентах;
- идемпотентность операции.

## Разделение очередей

Очереди заданы в [app/celery_app.py](./app/celery_app.py):

- `default` - обычные фоновые задачи;
- `emails` - уведомления;
- `payments` - платежи;
- `reports` - тяжелые отчеты;
- `scheduled` - задачи от beat.

Маршрутизация:

```python
task_routes={
    "app.tasks.payments.*": {"queue": "payments"},
    "app.tasks.reports.*": {"queue": "reports"},
}
```

## Масштабирование worker

В compose разные worker слушают разные очереди:

```bash
docker compose up --scale worker-default=3 -d
docker compose up --scale worker-reports=2 -d
```

Платежный worker специально один:

```yaml
worker-payments:
  command: celery -A app.celery_app worker -Q payments --concurrency=1
```

Так можно масштабировать быстрые задачи отдельно от тяжелых и чувствительных.

## Мониторинг

Flower включен в compose:

```text
http://localhost:5555
```

Worker запускаются с `--events`, чтобы Flower видел события задач.

Базовый production-мониторинг должен включать:

- worker online/offline;
- длину очередей;
- task success/failure rate;
- latency задач;
- runtime задач;
- retries;
- broker health;
- result backend health;
- логи с `task_id` и бизнес-ключами.

## Безопасность

В этом скелете:

- используется JSON-сериализация;
- Pickle не включен;
- broker credentials берутся из env;
- контейнер запускается не от root;
- задачи разделены по очередям;
- result backend имеет `result_expires`;
- платежная задача использует `idempotency_key`.

Что добавить в реальном production:

- TLS для broker/result backend;
- отдельные пользователи RabbitMQ с минимальными правами;
- secret manager вместо `.env` на сервере;
- network policies/security groups;
- не логировать токены, пароли и персональные данные;
- валидацию аргументов задач на стороне producer;
- ограничения ресурсов контейнеров;
- алерты.

## Полный сценарий

```bash
docker compose up --build -d
docker compose run --rm client python scripts/send_demo.py --wait
docker compose logs -f worker-default
```

Production-чеклист лежит в [deploy/production-checklist.md](./deploy/production-checklist.md).
