import argparse
import random
import time
from pprint import pprint

from celery.result import AsyncResult

from celery_app import app
from tasks import flaky_task, quick_task, slow_task


def send_burst():
    sent = []

    for index in range(1, 11):
        sent.append(("quick", quick_task.delay(index)))

    for index in range(1, 4):
        sent.append(("slow", slow_task.delay(index, seconds=5)))

    for index in range(1, 6):
        should_fail = index % 2 == 0
        sent.append(("flaky", flaky_task.delay(index, should_fail=should_fail)))

    return sent


def wait_for_results(sent):
    print("\nResults:")

    for label, result in sent:
        async_result = AsyncResult(result.id, app=app)
        print(f"\n{label}: {result.id}")
        pprint(async_result.get(timeout=30, propagate=False))
        print(f"status: {async_result.status}")


def run_loop(delay):
    while True:
        if random.random() < 0.7:
            result = quick_task.delay(random.randint(1, 1000))
            print(f"quick: {result.id}")
        elif random.random() < 0.8:
            result = slow_task.delay(random.randint(1, 1000), seconds=3)
            print(f"slow: {result.id}")
        else:
            result = flaky_task.delay(random.randint(1, 1000), should_fail=True)
            print(f"flaky: {result.id}")

        time.sleep(delay)


def main():
    parser = argparse.ArgumentParser(description="Generate Celery monitoring traffic.")
    parser.add_argument("--burst", action="store_true", help="Send one burst of tasks.")
    parser.add_argument("--loop", action="store_true", help="Send tasks forever.")
    parser.add_argument("--wait", action="store_true", help="Wait for burst results.")
    parser.add_argument("--delay", type=float, default=2.0, help="Delay for loop mode.")
    args = parser.parse_args()

    if args.loop:
        run_loop(args.delay)
        return

    if args.burst:
        sent = send_burst()
        for label, result in sent:
            print(f"{label}: {result.id}")

        if args.wait:
            wait_for_results(sent)
        return

    parser.print_help()


if __name__ == "__main__":
    main()
