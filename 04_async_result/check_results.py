import argparse
from pprint import pprint

from celery.result import AsyncResult

from celery_app import app
from task_store import load_task_ids


def print_result_info(label, task_id, wait, raise_errors):
    result = AsyncResult(task_id, app=app)

    print(f"\n{label}")
    print(f"task_id: {task_id}")
    print(f"status: {result.status}")
    print(f"ready: {result.ready()}")
    print(f"successful: {result.successful()}")
    print(f"failed: {result.failed()}")

    if wait:
        print(f"get(timeout=10, propagate={raise_errors}):")
        try:
            pprint(result.get(timeout=10, propagate=raise_errors))
        except Exception as exc:
            print(f"raised: {type(exc).__name__}: {exc}")
        print(f"status after get: {result.status}")

    if result.ready():
        print("result attribute:")
        pprint(result.result)

    if result.failed():
        print("traceback:")
        print(result.traceback)


def main():
    parser = argparse.ArgumentParser(description="Inspect Celery AsyncResult objects.")
    parser.add_argument(
        "--wait",
        action="store_true",
        help="Wait for each result with AsyncResult.get(timeout=10).",
    )
    parser.add_argument(
        "--raise-errors",
        action="store_true",
        help="Use the default get() behavior and raise task exceptions.",
    )
    args = parser.parse_args()

    task_ids = load_task_ids()

    if not task_ids:
        print("No saved task ids. Run python send_tasks.py first.")
        return

    for label, task_id in task_ids.items():
        print_result_info(label, task_id, args.wait, args.raise_errors)


if __name__ == "__main__":
    main()
