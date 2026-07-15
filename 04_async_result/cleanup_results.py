from celery.result import AsyncResult

from celery_app import app
from task_store import load_task_ids


def main():
    task_ids = load_task_ids()

    if not task_ids:
        print("No saved task ids. Run python send_tasks.py first.")
        return

    for label, task_id in task_ids.items():
        result = AsyncResult(task_id, app=app)
        result.forget()
        print(f"forgot {label}: {task_id}")


if __name__ == "__main__":
    main()
