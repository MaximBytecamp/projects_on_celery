# 07. Очереди и маршрутизация

Небольшой проект для закрепления очередей и routing в Celery:

- несколько очередей;
- routing;
- разные worker под разные очереди;
- разделение тяжелых и легких задач;
- приоритеты;
- настройка `task_routes`;
- запуск worker для конкретной очереди.

В этом проекте используется RabbitMQ: он хорошо показывает exchange, routing key, очереди и приоритеты.

## Установка

```bash
cd 07_queues_routing
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## RabbitMQ

```bash
docker compose up -d
```

RabbitMQ Management UI:

```text
http://localhost:15672
login: guest
password: guest
```

## Очереди проекта

В [celery_app.py](./celery_app.py) объявлены очереди:

- `light` - быстрые задачи;
- `heavy` - тяжелые задачи;
- `notifications` - письма и уведомления;
- `critical` - срочные задачи с приоритетом;
- `default` - запасная очередь.

## Настройка `task_routes`

Маршрутизация задач задается в `app.conf.task_routes`:

```python
task_routes={
    "tasks.process_light_job": {
        "queue": "light",
        "routing_key": "task.light",
    },
    "tasks.process_heavy_job": {
        "queue": "heavy",
        "routing_key": "task.heavy",
    },
}
```

Если вызвать:

```python
process_heavy_job.delay("video-42", seconds=10)
```

Celery сам отправит задачу в очередь `heavy`.

## Запуск worker для всех очередей

```bash
celery -A celery_app worker --loglevel=info -Q default,light,heavy,notifications,critical
```

## Разные worker под разные очереди

Легкие задачи:

```bash
celery -A celery_app worker --loglevel=info -n light@%h -Q light --concurrency=4
```

Тяжелые задачи:

```bash
celery -A celery_app worker --loglevel=info -n heavy@%h -Q heavy --concurrency=1
```

Уведомления:

```bash
celery -A celery_app worker --loglevel=info -n notifications@%h -Q notifications --concurrency=2
```

Критичные задачи:

```bash
celery -A celery_app worker --loglevel=info -n critical@%h -Q critical --concurrency=1
```

`-Q` говорит worker, какие очереди слушать. Если worker слушает только `light`, он не возьмет задачи из `heavy`.

## Разделение тяжелых и легких задач

Легкие задачи можно выполнять с высокой параллельностью:

```bash
celery -A celery_app worker --loglevel=info -n light@%h -Q light --concurrency=8
```

Тяжелые задачи лучше ограничить:

```bash
celery -A celery_app worker --loglevel=info -n heavy@%h -Q heavy --concurrency=1
```

Так тяжелая обработка не забьет все worker-процессы и не задержит быстрые операции.

## Отправка задач

```bash
python send_examples.py --wait
```

Скрипт отправляет:

- легкие задачи в `light`;
- тяжелые задачи в `heavy`;
- уведомления в `notifications`;
- срочные задачи в `critical`;
- одну задачу с явным переопределением `queue`.

## Routing key

Очереди привязаны к exchange `demo.routing` через routing keys:

```python
Queue("heavy", task_exchange, routing_key="task.heavy")
```

Задачу можно отправить не только через `queue`, но и через `exchange` + `routing_key`:

```python
process_light_job.apply_async(
    args=("manual-route",),
    exchange="demo.routing",
    routing_key="task.light",
)
```

## Приоритеты

Очередь `critical` объявлена с `x-max-priority=10`:

```python
Queue(
    "critical",
    task_exchange,
    routing_key="task.critical",
    queue_arguments={"x-max-priority": 10},
)
```

Отправка с приоритетом:

```python
process_critical_job.apply_async(
    args=("urgent-1",),
    priority=9,
)
```

Большее число - выше приоритет.

Проверить приоритеты:

```bash
celery -A celery_app worker --loglevel=info -Q critical --concurrency=1
python send_examples.py --priority-demo --wait
```

Чтобы эффект был заметнее, worker лучше запускать с `--concurrency=1`.

## Полный сценарий

Терминал 1:

```bash
docker compose up -d
celery -A celery_app worker --loglevel=info -n light@%h -Q light --concurrency=4
```

Терминал 2:

```bash
celery -A celery_app worker --loglevel=info -n heavy@%h -Q heavy --concurrency=1
```

Терминал 3:

```bash
celery -A celery_app worker --loglevel=info -n notifications@%h -Q notifications --concurrency=2
```

Терминал 4:

```bash
python send_examples.py --wait
```
