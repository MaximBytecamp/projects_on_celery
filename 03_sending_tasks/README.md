# 03. Отправка задач

Небольшой проект для закрепления способов отправки задач:

- `.delay()`;
- `.apply_async()`;
- аргументы задачи;
- `countdown`;
- `eta`;
- `expires`;
- `priority`;
- `queue`;
- `routing_key`.

В этом примере используется RabbitMQ, потому что `queue`, `routing_key` и `priority` хорошо раскрываются именно в AMQP-брокере.

## Установка

```bash
cd 03_sending_tasks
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

## Запуск worker

Worker на все очереди:

```bash
celery -A celery_app worker --loglevel=info -Q default,emails,reports
```

Worker только на email-очередь:

```bash
celery -A celery_app worker --loglevel=info -Q emails
```

Worker только на report-очередь:

```bash
celery -A celery_app worker --loglevel=info -Q reports
```

## Отправка всех примеров

```bash
python send_examples.py
```

С ожиданием результатов:

```bash
python send_examples.py --wait
```

## `.delay()`

`.delay()` - короткая форма отправки задачи. Она передает только аргументы задачи.

```python
echo_arguments.delay("created via delay", amount=3)
```

Это примерно то же самое, что:

```python
echo_arguments.apply_async(args=("created via delay",), kwargs={"amount": 3})
```

## `.apply_async()`

`.apply_async()` нужен, когда кроме аргументов надо передать параметры отправки:

```python
echo_arguments.apply_async(
    args=("created via apply_async",),
    kwargs={"amount": 5},
    countdown=10,
)
```

## Аргументы задачи

Позиционные аргументы передаются через `args`, именованные - через `kwargs`:

```python
echo_arguments.apply_async(
    args=("invoice",),
    kwargs={"amount": 1500, "currency": "RUB"},
)
```

## `countdown`

`countdown` откладывает выполнение на указанное количество секунд:

```python
echo_arguments.apply_async(args=("run later",), countdown=10)
```

## `eta`

`eta` задает точное время запуска:

```python
from datetime import datetime, timedelta, timezone

eta = datetime.now(timezone.utc) + timedelta(seconds=15)
echo_arguments.apply_async(args=("run at eta",), eta=eta)
```

## `expires`

`expires` задает срок годности задачи. Если worker не успел взять задачу до этого времени, задача будет отозвана.

```python
echo_arguments.apply_async(args=("short lived",), countdown=10, expires=5)
```

Этот пример удобно проверить так:

1. остановить worker;
2. отправить задачи `python send_examples.py`;
3. подождать больше 5 секунд;
4. запустить worker и увидеть, что просроченная задача не выполнится.

## `queue`

`queue` явно выбирает очередь:

```python
send_email.apply_async(
    kwargs={"email": "student@example.com", "subject": "Welcome"},
    queue="emails",
)
```

Если worker слушает только `reports`, задача из `emails` не будет выполнена этим worker.

## `routing_key`

`routing_key` используется брокером для маршрутизации задачи в нужную очередь через exchange:

```python
send_email.apply_async(
    kwargs={"email": "student@example.com", "subject": "Welcome"},
    exchange="demo.tasks",
    routing_key="task.email",
)
```

В [celery_app.py](./celery_app.py) очередь `emails` привязана к routing key `task.email`.

## `priority`

`priority` задает приоритет сообщения. В RabbitMQ очередь должна быть объявлена с `x-max-priority`.

```python
build_report.apply_async(
    kwargs={"report_id": 1},
    queue="reports",
    priority=9,
)
```

В этом проекте очередь `reports` поддерживает приоритеты от `0` до `10`. Большее число означает более высокий приоритет.

Чтобы надежно увидеть эффект, сначала отправьте задачи без запущенного worker, чтобы они накопились в RabbitMQ:

```bash
python send_examples.py --reports-only
```

Потом запустите worker только на `reports` с одним процессом и маленьким prefetch:

```bash
celery -A celery_app worker --loglevel=info -Q reports --concurrency=1 --prefetch-multiplier=1
```

Если worker уже запущен и сразу забирает сообщения по мере отправки, порядок выполнения может выглядеть как обычный FIFO, потому что задачам не удалось накопиться в очереди.
