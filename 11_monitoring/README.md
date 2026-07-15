# 11. Мониторинг Celery

Небольшой проект для закрепления мониторинга Celery:

- Flower;
- просмотр задач;
- просмотр worker;
- мониторинг очередей;
- статусы задач;
- Prometheus;
- Grafana;
- логи;
- алерты.

## Что запускается

`docker-compose.yml` поднимает:

- `redis` - broker и result backend;
- `worker` - Celery worker с включенными events;
- `flower` - веб-интерфейс Celery;
- `prometheus` - сбор метрик Flower;
- `grafana` - дашборд поверх Prometheus;
- `client` - контейнер для отправки демонстрационных задач.

## Запуск

```bash
cd 11_monitoring
docker compose up --build -d
```

Проверить контейнеры:

```bash
docker compose ps
```

## Адреса

Flower:

```text
http://localhost:5555
```

Prometheus:

```text
http://localhost:9090
```

Grafana:

```text
http://localhost:3000
login: admin
password: admin
```

## Отправить демонстрационную нагрузку

```bash
docker compose run --rm client python load_generator.py --burst --wait
```

Постоянная генерация задач:

```bash
docker compose run --rm client python load_generator.py --loop --delay 3
```

## Flower

Flower показывает:

- список worker;
- активные, ожидающие и завершенные задачи;
- аргументы задач;
- runtime;
- успешные и упавшие задачи;
- broker/queue-информацию;
- события Celery.

Важно: worker запущен с `--events`, чтобы Flower получал события:

```bash
celery -A celery_app worker --loglevel=info --events
```

В compose это уже включено.

## Просмотр задач

Откройте Flower:

```text
http://localhost:5555/tasks
```

Запустите нагрузку:

```bash
docker compose run --rm client python load_generator.py --burst --wait
```

В Flower можно увидеть:

- `tasks.quick_task` со статусом `SUCCESS`;
- `tasks.slow_task` в `ACTIVE`, потом `SUCCESS`;
- `tasks.flaky_task` иногда в `FAILURE`.

## Просмотр worker

Worker виден здесь:

```text
http://localhost:5555/workers
```

Полезно смотреть:

- online/offline;
- processed tasks;
- load average;
- active queues;
- runtime и child processes.

## Мониторинг очередей

В проекте есть очереди:

- `default`;
- `slow`;
- `errors`.

Маршруты находятся в [celery_app.py](./celery_app.py):

```python
task_routes={
    "tasks.slow_task": {"queue": "slow"},
    "tasks.flaky_task": {"queue": "errors"},
}
```

Worker слушает все три:

```bash
celery -A celery_app worker -Q default,slow,errors
```

Если запустить worker только на одну очередь, остальные задачи будут копиться:

```bash
docker compose stop worker
docker compose run --rm worker celery -A celery_app worker --loglevel=info --events -Q default
```

После этого отправьте нагрузку и посмотрите очереди во Flower.

## Статусы задач

Скрипт `load_generator.py --wait` печатает результат и статус.

В коде можно проверить статус через `AsyncResult`:

```python
from celery.result import AsyncResult

result = AsyncResult(task_id, app=app)
print(result.status)
print(result.result)
```

Типовые статусы:

- `PENDING`;
- `STARTED`;
- `SUCCESS`;
- `FAILURE`;
- `RETRY`;
- `REVOKED`.

## Prometheus

Prometheus собирает метрики Flower:

```text
http://localhost:9090/targets
```

Цель `flower:5555` должна быть `UP`.

Примеры запросов:

```promql
up{job="flower"}
```

```promql
rate(flower_task_runtime_seconds_count[1m])
```

```promql
flower_worker_online
```

Названия метрик могут немного отличаться между версиями Flower. Самый надежный способ посмотреть доступные метрики:

```text
http://localhost:5555/metrics
```

## Grafana

Grafana автоматически получает datasource Prometheus и учебный дашборд `Celery Monitoring Demo`.

Открыть:

```text
http://localhost:3000/d/celery-monitoring-demo
```

На дашборде есть панели:

- Flower target up;
- online worker;
- task throughput;
- failed task events;
- average task runtime.

## Логи

Логи worker:

```bash
docker compose logs -f worker
```

Логи Flower:

```bash
docker compose logs -f flower
```

Логи Prometheus:

```bash
docker compose logs -f prometheus
```

Логи Grafana:

```bash
docker compose logs -f grafana
```

Для production обычно добавляют централизованный сбор логов: Loki, ELK/OpenSearch, Datadog, CloudWatch или другой стек.

## Алерты

Учебные правила лежат в [prometheus/alerts.yml](./prometheus/alerts.yml):

- `FlowerTargetDown` - Prometheus не может опросить Flower;
- `CeleryWorkerOffline` - Flower не видит online worker;
- `CeleryTaskFailuresDetected` - появились failed-задачи;
- `CeleryHighAverageRuntime` - среднее время выполнения задач выросло.

Посмотреть алерты:

```text
http://localhost:9090/alerts
```

В production к Prometheus обычно добавляют Alertmanager, который отправляет уведомления в Slack, Telegram, email или PagerDuty.

## Полный сценарий

```bash
docker compose up --build -d
docker compose run --rm client python load_generator.py --burst --wait
docker compose logs -f worker
```

Затем открыть:

- Flower: `http://localhost:5555`;
- Prometheus targets: `http://localhost:9090/targets`;
- Prometheus alerts: `http://localhost:9090/alerts`;
- Grafana: `http://localhost:3000`.

Остановить проект:

```bash
docker compose down
```
