import argparse
from pprint import pprint

from tasks import slow_task


def main():
    parser = argparse.ArgumentParser(description="Send demo tasks to a Celery worker.")
    parser.add_argument("--count", type=int, default=6, help="How many tasks to send.")
    parser.add_argument("--seconds", type=int, default=5, help="Task duration in seconds.")
    parser.add_argument(
        "--wait",
        action="store_true",
        help="Wait for task results and print worker process/thread details.",
    )
    args = parser.parse_args()

    results = []

    for index in range(1, args.count + 1):
        result = slow_task.delay(label=f"task-{index}", seconds=args.seconds)
        results.append(result)
        print(f"sent task-{index}: {result.id}")

    if not args.wait:
        print("\nTasks were sent. Check the worker logs.")
        return

    print("\nResults:")
    for result in results:
        pprint(result.get(timeout=args.seconds + 20))


if __name__ == "__main__":
    main()
