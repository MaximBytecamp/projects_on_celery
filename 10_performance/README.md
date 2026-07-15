# 10. Производительность Celery

Небольшой проект для закрепления тем производительности:

- `concurrency`;
- `prefetch multiplier`;
- количество worker;
- `autoscale`;
- нагрузка на Redis/RabbitMQ;
- размер задач;
- сериализация;
- JSON vs Pickle;
- memory leaks;
- долгие задачи;
- короткие задачи.

Проект можно запускать с Redis или RabbitMQ. По умолчанию используется Redis.

## Установка

```bash
cd 10_performance
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Broker

Запустить Redis и RabbitMQ:

```bash
docker compose up -d
```

По умолчанию:

```text
broker: redis://localhost:6379/0
backend: redis://localhost:6379/1
```

RabbitMQ Management UI:

```text
http://localhost:15672
login: guest
password: guest
```

## Посмотреть текущую конфигурацию

```bash
python show_config.py
```

## Базовый worker

```bash
celery -A celery_app worker --loglevel=info --concurrency=4
```

## Быстрый benchmark

Во втором терминале:

```bash
python run_benchmark.py --scenario short --count 100 --wait
```

Сценарии:

```bash
python run_benchmark.py --scenario short --count 100 --wait
python run_benchmark.py --scenario long --count 20 --seconds 5 --wait
python run_benchmark.py --scenario payload --count 50 --payload-kb 256 --wait
python run_benchmark.py --scenario leak --count 20 --payload-kb 512 --wait
```

## `concurrency`

`concurrency` задает количество параллельных исполнителей внутри worker.

```bash
celery -A celery_app worker --loglevel=info --concurrency=1
celery -A celery_app worker --loglevel=info --concurrency=4
celery -A celery_app worker --loglevel=info --concurrency=8
```

Сравните:

```bash
python run_benchmark.py --scenario short --count 200 --wait
python run_benchmark.py --scenario long --count 40 --seconds 3 --wait
```

Короткие задачи часто упираются в broker, сериализацию и накладные расходы. Долгие задачи сильнее выигрывают от параллельности, если ресурсов CPU/I/O хватает.

## `prefetch multiplier`

Prefetch задает, сколько задач worker заранее забирает из broker:

```python
worker_prefetch_multiplier = 1
```

В этом проекте настройка читается из env:

```bash
WORKER_PREFETCH_MULTIPLIER=1 celery -A celery_app worker --loglevel=info --concurrency=4
WORKER_PREFETCH_MULTIPLIER=4 celery -A celery_app worker --loglevel=info --concurrency=4
```

Для долгих задач часто безопаснее `1`, чтобы один worker не забрал слишком много задач и не держал их у себя. Для коротких задач большее значение может поднять throughput.

## Количество worker

Можно масштабировать не только `concurrency`, но и количество worker-процессов:

```bash
celery -A celery_app worker --loglevel=info -n worker1@%h --concurrency=2
celery -A celery_app worker --loglevel=info -n worker2@%h --concurrency=2
```

Итоговая параллельность примерно:

```text
количество worker * concurrency
```

Если запущено 2 worker по `--concurrency=2`, всего доступно около 4 параллельных исполнителей.

## `autoscale`

Autoscale позволяет worker менять количество процессов:

```bash
celery -A celery_app worker --loglevel=info --autoscale=8,2
```

Формат:

```text
--autoscale=max,min
```

В примере worker держит минимум 2 процесса и может вырасти до 8 под нагрузкой.

## Нагрузка на Redis/RabbitMQ

Broker получает нагрузку от:

- количества отправляемых задач;
- размера сообщений;
- количества результатов;
- prefetch;
- количества worker;
- частоты polling/ack;
- serializer.

Redis:

```bash
BROKER_URL=redis://localhost:6379/0 RESULT_BACKEND=redis://localhost:6379/1 \
celery -A celery_app worker --loglevel=info --concurrency=4
```

RabbitMQ:

```bash
BROKER_URL=pyamqp://guest:guest@localhost:5672// RESULT_BACKEND=rpc:// \
celery -A celery_app worker --loglevel=info --concurrency=4
```

Для broker-нагрузки сравните маленькие и большие сообщения:

```bash
python run_benchmark.py --scenario payload --count 50 --payload-kb 16 --wait
python run_benchmark.py --scenario payload --count 50 --payload-kb 1024 --wait
```

Большие задачи медленнее сериализуются, дольше идут через broker и сильнее нагружают result backend.

## Размер задач

Хорошая практика: передавать в задачу не большой объект, а идентификатор.

Плохо:

```python
process_payload.delay(huge_document)
```

Лучше:

```python
process_document.delay(document_id)
```

Большие payload увеличивают:

- время сериализации;
- объем сетевого трафика;
- нагрузку на broker;
- память worker;
- размер результата в backend.

## Сериализация

По умолчанию проект использует JSON:

```bash
TASK_SERIALIZER=json RESULT_SERIALIZER=json ACCEPT_CONTENT=json \
celery -A celery_app worker --loglevel=info --concurrency=4
```

JSON безопаснее и совместимее между языками, но поддерживает ограниченный набор типов.

## JSON vs Pickle

Pickle может сериализовать больше Python-объектов, но небезопасен для недоверенных сообщений. Не включайте Pickle, если broker может получать сообщения от внешних или неизвестных производителей.

Демо Pickle:

```bash
TASK_SERIALIZER=pickle RESULT_SERIALIZER=pickle ACCEPT_CONTENT=json,pickle \
celery -A celery_app worker --loglevel=info --concurrency=4
```

Во втором терминале с теми же env:

```bash
TASK_SERIALIZER=pickle RESULT_SERIALIZER=pickle ACCEPT_CONTENT=json,pickle \
python run_benchmark.py --scenario payload --count 50 --payload-kb 256 --wait
```

Сравните с JSON:

```bash
TASK_SERIALIZER=json RESULT_SERIALIZER=json ACCEPT_CONTENT=json \
python run_benchmark.py --scenario payload --count 50 --payload-kb 256 --wait
```

## Memory leaks

В `leaky_task` есть учебная утечка: задача добавляет данные в глобальный список worker-процесса.

```bash
python run_benchmark.py --scenario leak --count 50 --payload-kb 512 --wait
```

Защита на уровне worker:

```bash
celery -A celery_app worker --loglevel=info --concurrency=2 --max-tasks-per-child=20
```

Или ограничение по памяти:

```bash
celery -A celery_app worker --loglevel=info --concurrency=2 --max-memory-per-child=150000
```

`--max-tasks-per-child` периодически заменяет worker-процессы и помогает переживать утечки в библиотеках или коде задач.

## Долгие задачи

Для долгих задач часто полезно:

- `worker_prefetch_multiplier=1`;
- отдельная очередь;
- отдельный worker с небольшой `concurrency`;
- time limits;
- прогресс и идемпотентность.

Команда:

```bash
WORKER_PREFETCH_MULTIPLIER=1 celery -A celery_app worker --loglevel=info --concurrency=2
python run_benchmark.py --scenario long --count 20 --seconds 10 --wait
```

## Короткие задачи

Для коротких задач важны накладные расходы. Иногда выгоднее батчить работу:

```text
1000 задач по 1 ms могут быть хуже, чем 10 задач по 100 items
```

Проверка:

```bash
python run_benchmark.py --scenario short --count 500 --wait
```

Если throughput низкий, смотрите:

- broker;
- serializer;
- размер результата;
- prefetch;
- количество worker;
- слишком мелкую гранулярность задач.

## Полный сценарий

Терминал 1:

```bash
docker compose up -d
WORKER_PREFETCH_MULTIPLIER=1 celery -A celery_app worker --loglevel=info --concurrency=4
```

Терминал 2:

```bash
python show_config.py
python run_benchmark.py --scenario short --count 200 --wait
python run_benchmark.py --scenario long --count 40 --seconds 3 --wait
python run_benchmark.py --scenario payload --count 50 --payload-kb 256 --wait
```
