# 05. Retry и идемпотентность задач

Небольшой проект для закрепления устойчивого выполнения задач:

- `retry`;
- `max_retries`;
- `countdown` между попытками;
- exponential backoff;
- обработка исключений;
- `autoretry_for`;
- `retry_backoff`;
- `retry_jitter`;
- dead tasks;
- идемпотентность задач.

## Установка

```bash
cd 05_retries_idempotency
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Redis

```bash
docker compose up -d
```

## Запуск worker

Для демонстрации порядка попыток удобно запустить один процесс:

```bash
celery -A celery_app worker --loglevel=info --concurrency=1
```

## Отправить задачи

```bash
python reset_state.py
python send_examples.py
```

Проверить статусы:

```bash
python inspect_results.py
```

Подождать результаты и увидеть ошибки:

```bash
python inspect_results.py --wait
```

## Ручной retry

В [tasks.py](./tasks.py) задача `manual_retry_task` сама ловит временную ошибку и вызывает:

```python
raise self.retry(exc=exc, countdown=2)
```

`countdown=2` означает паузу 2 секунды перед следующей попыткой.

## `max_retries`

```python
@app.task(bind=True, max_retries=3)
def manual_retry_task(self, operation_id, fail_times=2):
    ...
```

Если временная ошибка случается дольше, чем разрешено `max_retries`, задача переходит в `FAILURE`.

## Exponential backoff

В `manual_backoff_task` задержка считается вручную:

```python
countdown = min(2 ** self.request.retries, 30)
raise self.retry(exc=exc, countdown=countdown)
```

Пример задержек: `1`, `2`, `4`, `8`, но не больше `30` секунд.

## Обработка исключений

В `handle_exceptions_task` показана разница:

- `TemporaryExternalError` можно повторять;
- `PermanentValidationError` повторять бессмысленно, задача сразу падает.

Идея: retry нужен только для временных проблем: сеть, timeout, перегрузка внешнего API.

## `autoretry_for`

`auto_retry_task` не вызывает `self.retry()` вручную. Celery делает это сам:

```python
@app.task(
    bind=True,
    autoretry_for=(TemporaryExternalError,),
    retry_kwargs={"max_retries": 5},
    retry_backoff=True,
    retry_backoff_max=30,
    retry_jitter=True,
)
def auto_retry_task(self, operation_id, fail_times=2):
    ...
```

## `retry_backoff`

`retry_backoff=True` включает exponential backoff для `autoretry_for`.

Можно указать число:

```python
retry_backoff=2
```

Тогда Celery будет использовать его как базовый множитель задержки.

## `retry_jitter`

`retry_jitter=True` добавляет случайный разброс к задержке. Это помогает не отправлять много повторных запросов одновременно, если внешний сервис ненадолго упал.

## Dead tasks

В Celery задача становится “dead” в практическом смысле, когда все попытки исчерпаны и она остается в `FAILURE`.

В этом проекте `always_dead_task` всегда падает:

```python
@app.task(bind=True, max_retries=2)
def always_dead_task(self, operation_id):
    raise self.retry(exc=TemporaryExternalError("still unavailable"), countdown=1)
```

После последней попытки:

- статус будет `FAILURE`;
- в result backend сохранится ошибка;
- в `AsyncResult.traceback` будет traceback.

Проверка:

```bash
python inspect_results.py --wait
```

## Идемпотентность задач

Идемпотентная задача дает один и тот же бизнес-результат при повторном запуске с тем же ключом.

В `charge_customer` используется `idempotency_key`:

```python
charge_customer.delay(
    idempotency_key="payment-1001",
    customer_id=42,
    amount=1990,
)
```

Если отправить такую задачу несколько раз с одним ключом, списание будет зарегистрировано один раз, а повторные запуски вернут уже сохраненный результат.

Это особенно важно для задач, которые:

- списывают деньги;
- создают заказ;
- отправляют письмо;
- вызывают внешний API;
- могут быть повторены из-за retry, timeout или падения worker.

## Полный сценарий

Терминал 1:

```bash
docker compose up -d
celery -A celery_app worker --loglevel=info --concurrency=1
```

Терминал 2:

```bash
python reset_state.py
python send_examples.py
python inspect_results.py
python inspect_results.py --wait
python send_examples.py --idempotency-only --wait
```
