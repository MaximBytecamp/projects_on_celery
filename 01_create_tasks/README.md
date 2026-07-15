# 01. Создание задач в Celery

Небольшой проект для закрепления базовых способов объявления задач:

- обычные задачи;
- задачи с аргументами;
- возвращаемые значения;
- декоратор `@app.task`;
- именованные задачи;
- `bind`-задачи;
- доступ к `self`;
- получение `task_id`.

## Установка

```bash
cd 01_create_tasks
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Быстрый запуск без Redis

Этот режим выполняет задачи сразу в текущем процессе. Он удобен, чтобы увидеть аргументы, результат и `task_id`.

```bash
python run_demo.py --eager
```

## Запуск через Celery worker

В отдельном терминале запустите Redis:

```bash
docker compose up -d
```

Затем запустите worker:

```bash
celery -A celery_app worker --loglevel=info
```

В другом терминале отправьте задачи:

```bash
python run_demo.py
```

## Что посмотреть в коде

- [celery_app.py](./celery_app.py) - создание объекта `Celery`;
- [tasks.py](./tasks.py) - разные варианты объявления задач;
- [run_demo.py](./run_demo.py) - отправка задач и чтение результатов.
