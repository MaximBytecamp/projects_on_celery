import argparse
from pprint import pprint

from celery.result import AsyncResult

from celery_app import app
from task_store import load_task_ids


def print_result(label, task_id, wait):
    result = AsyncResult(task_id, app=app)

    print(f"\n{label}")
    print(f"task_id: {task_id}")
    print(f"status: {result.status}")
    print(f"ready: {result.ready()}")
    print(f"successful: {result.successful()}")
    print(f"failed: {result.failed()}")

    if wait:
        print("get(timeout=60, propagate=False):")
        pprint(result.get(timeout=60, propagate=False))
        print(f"status after get: {result.status}")

    if result.ready():
        print("result:")
        pprint(result.result)

    if result.failed():
        print("traceback:")
        print(result.traceback)


def main():
    parser = argparse.ArgumentParser(description="Inspect retry demo results.")
    parser.add_argument("--wait", action="store_true", help="Wait for task results.")
    args = parser.parse_args()

    task_ids = load_task_ids()

    if not task_ids:
        print("No saved task ids. Run python send_examples.py first.")
        return

    for label, task_id in task_ids.items():
        print_result(label, task_id, args.wait)


if __name__ == "__main__":
    main()
