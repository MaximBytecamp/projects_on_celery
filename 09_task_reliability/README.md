# 09. Надежность задач

Небольшой проект для закрепления надежного выполнения Celery-задач:

- idempotency;
- duplicate tasks;
- lost tasks;
- acknowledged tasks;
- `acks_late`;
- `task_reject_on_worker_lost`;
- time limits;
- soft time limit;
- hard time limit;
- graceful shutdown.

По умолчанию проект использует RabbitMQ. Его можно переключить на Redis и своими глазами увидеть разницу в работе acknowledgement и redelivery.

## Установка

```bash
cd 09_task_reliability
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Запуск брокеров

```bash
docker compose up -d
```

RabbitMQ Management UI:

```text
http://localhost:15672
login: guest
password: guest
```

Redis доступен по адресу `redis://localhost:6379/0`.

## Базовый запуск worker

RabbitMQ используется по умолчанию:

```bash
celery -A celery_app worker --loglevel=info --concurrency=1
```

Тот же worker с Redis:

```bash
CELERY_BROKER=redis celery -A celery_app worker --loglevel=info --concurrency=1
```

При отправке задач нужно выбрать тот же broker:

```bash
CELERY_BROKER=redis python send_examples.py --duplicates --wait
```

Для демонстрации надежности часто удобнее `--concurrency=1`, чтобы порядок выполнения был очевидным.

## Простая разница между RabbitMQ и Redis

RabbitMQ сам знает, какие задачи worker еще не подтвердил. Если соединение с worker оборвалось, RabbitMQ возвращает такие задачи в очередь.

У Redis нет своего ACK для Celery. Celery сохраняет полученную задачу в служебных Redis-ключах `unacked` и `unacked_index`. После ACK эти записи удаляются. Если ACK долго нет, Celery возвращает задачу в очередь по таймеру `visibility_timeout`.

Из-за этого настройка Redis требует компромисса:

- короткий `visibility_timeout` может повторно запустить долгую, но еще работающую задачу;
- длинный `visibility_timeout` заставляет дольше ждать возврата задачи после аварии.

По умолчанию в проекте `visibility_timeout` равен 3600 секундам. Его можно изменить переменной окружения.

## Демо Redis `visibility_timeout`

В первом терминале запустите Redis-worker с коротким таймером:

```bash
CELERY_BROKER=redis VISIBILITY_TIMEOUT=10 celery -A celery_app worker --loglevel=info --concurrency=1
```

Во втором терминале отправьте задачу, которая работает 30 секунд:

```bash
python reset_state.py
CELERY_BROKER=redis python send_examples.py --ack-task late --seconds 30
```

Пока задача работает, можно посмотреть служебные ключи Redis:

```bash
python inspect_redis.py
```

Примерно через 10 секунд Celery вернет еще не подтвержденную задачу в очередь. Проверка выполняется периодически, поэтому возврат может произойти чуть позже. После завершения первого запуска задача выполнится повторно. Это будет видно по двум событиям `started` и `finished` с одним `task_id`:

```bash
python inspect_state.py
```

Для сравнения запустите такую же 30-секундную задачу с RabbitMQ. RabbitMQ не использует Redis `visibility_timeout`, поэтому работающая задача не дублируется просто из-за прошедших 10 секунд.

Важно: `VISIBILITY_TIMEOUT` должен быть одинаковым у всех Redis-worker, работающих с этой очередью.

## Очистить учебное состояние

```bash
python reset_state.py
```

Проект пишет side effects в SQLite-файл `reliability_state.sqlite3`.

## Idempotency

Идемпотентная задача безопасна при повторном запуске с тем же бизнес-ключом.

```python
idempotent_charge.delay(
    idempotency_key="payment-2001",
    customer_id=42,
    amount=1990,
)
```

Если задача будет доставлена дважды или повторится после падения worker, списание с тем же `idempotency_key` будет записано один раз.

Запуск:

```bash
python send_examples.py --duplicates --wait
python inspect_state.py
```

## Duplicate tasks

Duplicate task - ситуация, когда одна и та же бизнес-операция попадает в очередь больше одного раза или выполняется повторно после сбоя.

В проекте есть два контраста:

- `non_idempotent_charge` каждый раз пишет новое списание;
- `idempotent_charge` пишет одно списание на один `idempotency_key`.

Запуск `--duplicates` отправляет по три одинаковые бизнес-операции каждого типа.

## Acknowledged tasks

Acknowledgement - подтверждение broker, что worker взял ответственность за сообщение.

По умолчанию Celery ack-ает задачу рано: перед выполнением. Если worker погибнет во время выполнения, broker уже считает задачу обработанной. Такая задача может стать lost task.

```python
@app.task(bind=True)
def early_ack_job(...):
    ...
```

## Lost tasks

Lost task - задача, которую broker уже считает подтвержденной, но бизнес-операция не завершилась.

Демо:

1. Запустить worker:

   ```bash
   celery -A celery_app worker --loglevel=info --concurrency=1
   ```

2. Отправить долгую early-ack задачу:

   ```bash
   python send_examples.py --ack-demo
   ```

3. Во время выполнения убить worker жестко, например закрыть процесс через `kill -9`.
4. Запустить worker снова.
5. Проверить состояние:

   ```bash
   python inspect_state.py
   ```

Early-ack задача не вернется в очередь, потому что она уже была acknowledged.

## `acks_late`

`acks_late=True` переносит ack на момент после успешного выполнения задачи:

```python
@app.task(bind=True, acks_late=True)
def late_ack_job(...):
    ...
```

Если worker погибнет до завершения, broker может доставить задачу снова.

Это повышает надежность доставки, но требует идемпотентности, потому что задача может выполниться повторно.

## `task_reject_on_worker_lost`

`task_reject_on_worker_lost=True` просит Celery reject-нуть сообщение, если worker-процесс был потерян:

```python
@app.task(
    bind=True,
    acks_late=True,
    task_reject_on_worker_lost=True,
)
def reliable_late_ack_job(...):
    ...
```

В сочетании с `acks_late=True` это помогает вернуть задачу в очередь при аварийной потере worker.

## Time limits

Time limits защищают worker от зависших задач.

Soft limit дает задаче шанс аккуратно завершиться:

```python
@app.task(bind=True, soft_time_limit=3, time_limit=6)
def soft_limited_job(...):
    ...
```

Hard limit жестко убивает задачу, если она не завершилась после soft limit.

## Soft time limit

Внутри задачи можно поймать `SoftTimeLimitExceeded`:

```python
try:
    ...
except SoftTimeLimitExceeded:
    cleanup()
    raise
```

Демо:

```bash
python send_examples.py --limits --wait
python inspect_state.py
```

`soft_limited_job` успеет записать cleanup-событие.

## Hard time limit

Hard limit наступает после `time_limit`. Процесс задачи будет остановлен жестко, cleanup-код может не выполниться.

В проекте `hard_limited_job` специально работает дольше лимита.

## Graceful shutdown

Graceful shutdown - аккуратная остановка worker.

1. Отправьте долгую задачу:

   ```bash
   python send_examples.py --graceful
   ```

2. Нажмите `Ctrl+C` в терминале worker один раз.

Worker начнет warm shutdown: перестанет брать новые задачи и даст текущей задаче шанс завершиться.

Если нажать `Ctrl+C` повторно или убить процесс жестко, завершение уже не будет graceful.

## Полный быстрый сценарий

Терминал 1:

```bash
docker compose up -d
python reset_state.py
celery -A celery_app worker --loglevel=info --concurrency=1
```

Терминал 2:

```bash
python send_examples.py --duplicates --wait
python send_examples.py --limits --wait
python inspect_state.py
```

Для `lost tasks` и `task_reject_on_worker_lost` лучше пройти ручной сценарий с остановкой worker из разделов выше.
