# 04. AsyncResult и результаты задач

Небольшой проект для закрепления работы с результатами задач:

- `AsyncResult`;
- получение статуса;
- получение результата;
- ожидание результата;
- ошибки при выполнении;
- хранение traceback;
- очистка старых результатов.

## Установка

```bash
cd 04_async_result
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Redis

```bash
docker compose up -d
```

## Запуск worker

```bash
celery -A celery_app worker --loglevel=info
```

## Отправить задачи

Во втором терминале:

```bash
python send_tasks.py
```

Скрипт отправит:

- успешную быструю задачу;
- медленную задачу;
- задачу, которая завершится с ошибкой.

И сохранит `task_id` в файл `.task_ids.json`.

## Получение статуса через `AsyncResult`

```bash
python check_results.py
```

В коде:

```python
from celery.result import AsyncResult

result = AsyncResult(task_id, app=app)
print(result.status)
print(result.state)
print(result.ready())
print(result.successful())
print(result.failed())
```

Частые статусы:

- `PENDING` - результата еще нет или task_id неизвестен backend;
- `STARTED` - задача начала выполняться, если включен `task_track_started`;
- `SUCCESS` - задача завершилась успешно;
- `FAILURE` - задача завершилась с исключением;
- `RETRY` - задача ожидает повторной попытки;
- `REVOKED` - задача была отозвана.

## Получение результата

Если задача уже завершилась:

```python
if result.successful():
    print(result.result)
```

`result.result` не ждет задачу. Он просто читает текущее значение из result backend.

## Ожидание результата

```python
value = result.get(timeout=10)
```

`get()` блокирует текущий процесс, пока задача не завершится или пока не истечет `timeout`.

## Ошибки при выполнении

Если задача упала, `get()` по умолчанию заново выбросит исключение:

```python
try:
    result.get(timeout=10)
except Exception as exc:
    print(type(exc).__name__, exc)
```

Можно прочитать ошибку без повторного выбрасывания:

```python
value = result.get(timeout=10, propagate=False)
print(value)
```

В проекте это делает:

```bash
python check_results.py --wait
```

Чтобы увидеть стандартное поведение `get()` с повторным выбрасыванием исключения:

```bash
python check_results.py --wait --raise-errors
```

## Хранение traceback

Для упавшей задачи Celery сохраняет traceback в result backend:

```python
print(result.traceback)
```

В этом проекте задача `fail_task` специально выбрасывает `ValueError`, чтобы посмотреть `FAILURE`, объект ошибки и traceback.

## Очистка старых результатов

Есть два уровня очистки.

Удалить конкретный результат вручную:

```python
result.forget()
```

В проекте это делает:

```bash
python cleanup_results.py
```

Автоматическая очистка старых результатов настраивается через `result_expires`:

```python
app.conf.result_expires = 3600
```

Для Redis backend это означает TTL ключей с результатами. В [celery_app.py](./celery_app.py) стоит маленькое значение `result_expires=300`, чтобы в учебном проекте не копить старые результаты долго.

## Быстрый сценарий

Терминал 1:

```bash
docker compose up -d
celery -A celery_app worker --loglevel=info
```

Терминал 2:

```bash
python send_tasks.py
python check_results.py
python check_results.py --wait
python check_results.py --wait --raise-errors
python cleanup_results.py
python check_results.py
```

После `cleanup_results.py` статусы снова будут выглядеть как `PENDING`, потому что result backend больше не хранит эти результаты.
