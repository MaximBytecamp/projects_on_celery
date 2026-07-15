# 02. Запуск Celery Worker

Небольшой проект для закрепления запуска и управления worker:

- команда запуска worker;
- `--concurrency`;
- `prefork`;
- `solo`;
- `threads`;
- `eventlet` и `gevent`;
- количество процессов;
- логи worker;
- остановка worker;
- перезапуск worker.

## Установка

```bash
cd 02_worker_running
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Redis

```bash
docker compose up -d
```

## Базовая команда запуска worker

```bash
celery -A celery_app worker --loglevel=info
```

`-A celery_app` говорит Celery, где искать объект приложения `app`.

## Concurrency

`--concurrency` задает количество параллельных исполнителей внутри worker.

```bash
celery -A celery_app worker --loglevel=info --concurrency=4
```

После запуска отправьте пачку задач:

```bash
python send_tasks.py --count 8 --seconds 5
```

В логах worker будет видно, сколько задач выполняется одновременно.

## Pool: prefork

`prefork` - стандартный режим. Worker запускает несколько отдельных процессов.

```bash
celery -A celery_app worker --loglevel=info --pool=prefork --concurrency=4
```

Хорошо подходит для CPU-bound задач и обычных синхронных Python-задач.

В логах и результатах задач смотрите поле `pid`: при `prefork` у разных задач будут разные PID.

## Pool: solo

`solo` выполняет задачи последовательно в одном процессе.

```bash
celery -A celery_app worker --loglevel=info --pool=solo
```

Удобен для обучения и отладки. Параллельности нет, даже если отправить много задач.

## Pool: threads

`threads` запускает задачи в потоках внутри одного процесса.

```bash
celery -A celery_app worker --loglevel=info --pool=threads --concurrency=4
```

Полезен для I/O-bound задач. В результатах смотрите `pid` и `thread_id`: PID будет один, а потоки разные.

## Pool: eventlet

```bash
celery -A celery_app worker --loglevel=info --pool=eventlet --concurrency=100
```

`eventlet` рассчитан на большое количество I/O-bound задач. Для CPU-bound задач он не подходит.

## Pool: gevent

```bash
celery -A celery_app worker --loglevel=info --pool=gevent --concurrency=100
```

`gevent` похож по назначению на `eventlet`: много сетевых или других I/O-bound задач.

## Логи worker

Выводить логи в консоль:

```bash
celery -A celery_app worker --loglevel=info
```

Писать логи в файл:

```bash
celery -A celery_app worker --loglevel=info --logfile=logs/worker.log
```

Уровни логирования:

```bash
celery -A celery_app worker --loglevel=debug
celery -A celery_app worker --loglevel=warning
celery -A celery_app worker --loglevel=error
```

## Остановка worker

Мягкая остановка из терминала:

```bash
Ctrl+C
```

Остановка через Celery control:

```bash
celery -A celery_app control shutdown
```

## Перезапуск worker

В учебном варианте самый понятный способ:

1. остановить worker через `Ctrl+C`;
2. запустить команду worker заново.

Если worker запущен через systemd, Docker или supervisor, перезапуск обычно делает внешний менеджер процесса:

```bash
docker compose restart
```

## Быстрая проверка

Терминал 1:

```bash
docker compose up -d
celery -A celery_app worker --loglevel=info --pool=prefork --concurrency=2
```

Терминал 2:

```bash
python send_tasks.py --count 4 --seconds 3 --wait
```

Потом попробуйте заменить worker-команду на `solo`, `threads`, `eventlet` или `gevent` и сравнить поведение.
