# 06. Планировщик задач Celery Beat

Небольшой проект для закрепления планировщика Celery:

- периодические задачи;
- Celery Beat;
- расписание;
- interval schedule;
- crontab schedule;
- запуск beat;
- запуск worker + beat;
- задачи по расписанию.

## Установка

```bash
cd 06_celery_beat
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Redis

```bash
docker compose up -d redis
```

## Docker Compose

Запустить Redis, worker и Celery Beat в Docker:

```bash
docker compose up -d --build redis worker beat
```

Celery Beat хранит служебный schedule-файл внутри Docker volume:

```text
/var/lib/celery/beat/celerybeat-schedule
```

В проектную папку `celerybeat-schedule`, `-wal` и `-shm` при таком запуске не пишутся.

Посмотреть события из Docker volume:

```bash
docker compose --profile tools up events
```

Остановить контейнеры:

```bash
docker compose down
```

## Очистить старые события

```bash
python clear_events.py
```

Задачи пишут учебные события в `data/beat_events.jsonl`.

## Запуск worker

В первом терминале:

```bash
celery -A celery_app worker --loglevel=info
```

Worker выполняет задачи, которые Celery Beat отправляет в broker.

## Запуск Celery Beat

Во втором терминале:

```bash
celery -A celery_app beat --loglevel=info
```

Beat сам задачи не выполняет. Он только отправляет задачи в очередь по расписанию.

## Запуск worker + beat одной командой

Для локальной демонстрации можно запустить вместе:

```bash
celery -A celery_app worker --beat --loglevel=info
```

Короткий вариант:

```bash
celery -A celery_app worker -B --loglevel=info
```

В продакшене worker и beat обычно запускают отдельными процессами. Так проще перезапускать, масштабировать и не получить несколько активных beat-планировщиков одновременно.

## Посмотреть события

В третьем терминале:

```bash
python show_events.py
```

Следить за событиями в цикле:

```bash
python show_events.py --watch
```

## Interval schedule

Interval schedule запускает задачу через равные промежутки времени.

В [celery_app.py](./celery_app.py):

```python
"heartbeat-every-10-seconds": {
    "task": "tasks.heartbeat",
    "schedule": 10.0,
    "args": ("interval-10s",),
}
```

Эта задача отправляется каждые 10 секунд.

Еще один вариант через `timedelta`:

```python
"cleanup-every-30-seconds": {
    "task": "tasks.cleanup_demo_files",
    "schedule": timedelta(seconds=30),
}
```

## Crontab schedule

Crontab schedule похож на cron:

```python
"summary-every-minute": {
    "task": "tasks.create_minute_summary",
    "schedule": crontab(minute="*"),
}
```

Эта задача запускается в начале каждой минуты.

Примеры crontab:

```python
crontab(minute="*/5")                    # каждые 5 минут
crontab(hour=9, minute=0)                # каждый день в 09:00
crontab(hour="9-18", minute="*/30")      # каждые 30 минут с 09:00 до 18:59
crontab(day_of_week="mon", hour=10)      # каждый понедельник в 10:00
```

## Где задано расписание

Расписание находится в `app.conf.beat_schedule`:

```python
app.conf.beat_schedule = {
    "schedule-name": {
        "task": "tasks.task_name",
        "schedule": 10.0,
        "args": (...),
        "kwargs": {...},
    },
}
```

Ключ `"schedule-name"` - имя записи расписания.
`"task"` - имя задачи.
`"schedule"` - interval, `timedelta` или `crontab`.
`"args"` и `"kwargs"` - аргументы задачи.

## Задачи по расписанию

В проекте есть три периодические задачи:

- `heartbeat` - часто пишет heartbeat-событие;
- `cleanup_demo_files` - имитирует регулярную очистку;
- `create_minute_summary` - имитирует отчет каждую минуту через `crontab`.

## Полный сценарий

Терминал 1:

```bash
docker compose up -d redis
python clear_events.py
celery -A celery_app worker --loglevel=info
```

Терминал 2:

```bash
celery -A celery_app beat --loglevel=info
```

Терминал 3:

```bash
python show_events.py --watch
```
