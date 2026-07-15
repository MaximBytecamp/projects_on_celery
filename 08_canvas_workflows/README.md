# 08. Chains, Groups, Chords

Небольшой проект для закрепления Celery Canvas API:

- `chain`;
- последовательное выполнение задач;
- `group`;
- параллельное выполнение задач;
- `chord`;
- callback после группы задач;
- Canvas API;
- сложные сценарии обработки.

## Установка

```bash
cd 08_canvas_workflows
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Redis

```bash
docker compose up -d
```

## Запуск worker

Для `group` и `chord` лучше запустить несколько процессов:

```bash
celery -A celery_app worker --loglevel=info --concurrency=4
```

## Запустить все примеры

```bash
python run_workflows.py --all --wait
```

Запустить отдельные примеры:

```bash
python run_workflows.py --chain --wait
python run_workflows.py --group --wait
python run_workflows.py --chord --wait
python run_workflows.py --complex --wait
```

## Canvas API

Canvas API - это набор примитивов Celery для сборки workflow из задач:

- `signature` / `.s()` - описание вызова задачи;
- `chain` - последовательность;
- `group` - параллельный набор задач;
- `chord` - группа задач + callback после завершения всей группы.

Важно: Canvas не выполняет задачу сразу. Он сначала описывает граф выполнения, а запуск происходит через `apply_async()` или сокращения вроде `delay()`.

## `chain`

`chain` передает результат предыдущей задачи в следующую.

```python
workflow = chain(
    load_order.s(1001),
    calculate_order_total.s(),
    format_order_result.s("chain-demo"),
)

result = workflow.apply_async()
```

Поток данных:

```text
load_order(1001)
-> calculate_order_total(order)
-> format_order_result(total_info, "chain-demo")
```

## Последовательное выполнение задач

Последовательность удобна, когда следующая операция зависит от результата предыдущей:

- загрузить заказ;
- посчитать сумму;
- сохранить или отформатировать результат;
- отправить уведомление.

Если одна задача в цепочке падает, следующие задачи не запускаются.

## `group`

`group` запускает несколько независимых задач параллельно:

```python
workflow = group(calculate_order_total.s(order) for order in orders)
result = workflow.apply_async()
```

Результат группы - список результатов задач в порядке задач внутри группы.

## Параллельное выполнение задач

Параллельность видна, если worker запущен с `--concurrency=4`:

```bash
celery -A celery_app worker --loglevel=info --concurrency=4
python run_workflows.py --group --wait
```

Несколько задач будут выполняться одновременно разными worker-процессами.

## `chord`

`chord` - это `group` плюс callback:

```python
workflow = chord(
    [calculate_order_total.s(order) for order in orders],
    build_batch_report.s("daily-orders"),
)

result = workflow.apply_async()
```

Сначала выполняются все задачи header-группы. Когда все завершились, Celery запускает callback `build_batch_report`.

Для `chord` нужен result backend, потому что Celery должен где-то хранить результаты header-задач до запуска callback.

## Callback после группы задач

Callback получает список результатов группы первым аргументом:

```python
@app.task
def build_batch_report(results, report_name):
    ...
```

Если хотя бы одна задача в header-группе упала, callback не выполнится как успешная агрегация.

## Сложные сценарии обработки

В `--complex` примере каждая ветка header-группы сама является цепочкой:

```python
header = group(
    chain(
        load_order.s(order_id),
        calculate_order_total.s(),
    )
    for order_id in order_ids
)

workflow = chain(
    chord(header, build_batch_report.s("complex-orders")),
    notify_report_ready.s("ops@example.com"),
)
```

Получается сценарий:

1. Для каждого заказа параллельно выполнить mini-chain: загрузить заказ -> посчитать сумму.
2. После завершения всех веток собрать отчет.
3. После отчета отправить уведомление.

## Полный сценарий

Терминал 1:

```bash
docker compose up -d
celery -A celery_app worker --loglevel=info --concurrency=4
```

Терминал 2:

```bash
python run_workflows.py --all --wait
```
