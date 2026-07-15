# 12. Деплой Celery

Небольшой проект для закрепления способов деплоя Celery:

- запуск через Docker;
- Docker Compose;
- отдельный контейнер для worker;
- отдельный контейнер для beat;
- Redis/RabbitMQ в контейнере;
- systemd;
- supervisor;
- production-настройки;
- переменные окружения.

## Структура

- [Dockerfile](./Dockerfile) - образ приложения с Celery;
- [docker-compose.yml](./docker-compose.yml) - Redis + worker + beat + client;
- [docker-compose.rabbitmq.yml](./docker-compose.rabbitmq.yml) - override для RabbitMQ;
- [.env.example](./.env.example) - пример production-переменных;
- [deploy/systemd](./deploy/systemd) - примеры unit-файлов;
- [deploy/supervisor](./deploy/supervisor) - пример supervisor-конфига;
- [celery_app.py](./celery_app.py) - настройки Celery через env;
- [tasks.py](./tasks.py) - обычные и scheduled-задачи.

## Переменные окружения

Скопируйте пример:

```bash
cd 12_deploy_celery
cp .env.example .env
```

Основные переменные:

```text
BROKER_URL
RESULT_BACKEND
CELERY_LOG_LEVEL
CELERY_WORKER_CONCURRENCY
CELERY_WORKER_QUEUES
CELERY_WORKER_PREFETCH_MULTIPLIER
CELERY_RESULT_EXPIRES
CELERY_TIMEZONE
```

## Запуск через Docker

Собрать образ:

```bash
docker build -t celery-deploy-demo .
```

Запустить worker вручную, если Redis уже доступен:

```bash
docker run --rm --env-file .env celery-deploy-demo \
  celery -A celery_app worker --loglevel=info
```

## Docker Compose

Запустить Redis, worker и beat:

```bash
docker compose up --build -d
```

Посмотреть процессы:

```bash
docker compose ps
```

Посмотреть логи worker:

```bash
docker compose logs -f worker
```

Посмотреть логи beat:

```bash
docker compose logs -f beat
```

Остановить:

```bash
docker compose down
```

## Отдельный контейнер для worker

В compose worker - отдельный сервис:

```yaml
worker:
  command: celery -A celery_app worker --loglevel=${CELERY_LOG_LEVEL:-info}
```

Запустить только worker:

```bash
docker compose up --build worker
```

Масштабировать worker:

```bash
docker compose up --scale worker=3 -d
```

## Отдельный контейнер для beat

Beat - отдельный сервис:

```yaml
beat:
  command: celery -A celery_app beat --loglevel=${CELERY_LOG_LEVEL:-info}
```

Запускать несколько beat одновременно нельзя: один и тот же schedule может отправлять дубликаты задач. Обычно в production beat держат в одном экземпляре.

## Redis в контейнере

По умолчанию compose использует Redis:

```text
BROKER_URL=redis://redis:6379/0
RESULT_BACKEND=redis://redis:6379/1
```

Команда:

```bash
docker compose up --build -d redis worker beat
```

## RabbitMQ в контейнере

Для RabbitMQ есть override:

```bash
docker compose -f docker-compose.yml -f docker-compose.rabbitmq.yml up --build -d
```

RabbitMQ Management UI:

```text
http://localhost:15672
login: guest
password: guest
```

Override меняет:

```text
BROKER_URL=pyamqp://guest:guest@rabbitmq:5672//
RESULT_BACKEND=rpc://
```

## Проверка задач

Отправить обычные задачи:

```bash
docker compose run --rm client python send_demo.py --wait
```

Проверить worker ping:

```bash
docker compose run --rm client celery -A celery_app inspect ping
```

## Production-настройки

В проекте показаны базовые настройки:

```python
worker_prefetch_multiplier
task_acks_late
task_reject_on_worker_lost
task_track_started
result_expires
task_time_limit
task_soft_time_limit
```

Практичные production-правила:

- broker/result backend задавать только через env;
- worker и beat запускать отдельными процессами;
- beat держать в одном экземпляре;
- для долгих задач использовать отдельные очереди;
- включать time limits;
- включать `acks_late` только для идемпотентных задач;
- выставлять `result_expires`, чтобы backend не рос бесконечно;
- отправлять логи в stdout/stderr для контейнеров;
- использовать healthcheck/monitoring;
- ограничивать ресурсы контейнеров на уровне оркестратора.

## systemd

Примеры:

- [deploy/systemd/celery-worker.service](./deploy/systemd/celery-worker.service);
- [deploy/systemd/celery-beat.service](./deploy/systemd/celery-beat.service);
- [deploy/systemd/celery.env.example](./deploy/systemd/celery.env.example).

Схема установки на сервере:

```bash
sudo cp deploy/systemd/celery-worker.service /etc/systemd/system/
sudo cp deploy/systemd/celery-beat.service /etc/systemd/system/
sudo cp deploy/systemd/celery.env.example /etc/celery.env
sudo systemctl daemon-reload
sudo systemctl enable --now celery-worker
sudo systemctl enable --now celery-beat
```

Логи:

```bash
journalctl -u celery-worker -f
journalctl -u celery-beat -f
```

Перезапуск:

```bash
sudo systemctl restart celery-worker
sudo systemctl restart celery-beat
```

## supervisor

Пример:

- [deploy/supervisor/celery.conf](./deploy/supervisor/celery.conf).

Схема установки:

```bash
sudo cp deploy/supervisor/celery.conf /etc/supervisor/conf.d/celery.conf
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl status
```

Перезапуск:

```bash
sudo supervisorctl restart celery-worker:*
sudo supervisorctl restart celery-beat
```

## Полный сценарий

```bash
cd 12_deploy_celery
cp .env.example .env
docker compose up --build -d
docker compose run --rm client python send_demo.py --wait
docker compose logs -f worker
```
