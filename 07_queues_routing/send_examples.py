import argparse
from pprint import pprint

from celery.result import AsyncResult

from celery_app import app
from tasks import (
    process_critical_job,
    process_heavy_job,
    process_light_job,
    send_notification,
)


def remember(sent, title, async_result):
    sent.append((title, async_result.id))
    print(f"{title}: {async_result.id}")


def send_regular_examples(sent):
    for index in range(1, 5):
        remember(
            sent,
            f"light job {index}",
            process_light_job.delay(f"light-{index}", seconds=1),
        )

    for index in range(1, 3):
        remember(
            sent,
            f"heavy job {index}",
            process_heavy_job.delay(f"heavy-{index}", seconds=5),
        )

    remember(
        sent,
        "notification",
        send_notification.delay("student@example.com", "Routing demo"),
    )

    remember(
        sent,
        "critical high priority",
        process_critical_job.apply_async(args=("critical-high",), priority=9),
    )

    remember(
        sent,
        "manual route by routing_key",
        process_light_job.apply_async(
            args=("manual-routing-key",),
            kwargs={"seconds": 1},
            exchange="demo.routing",
            routing_key="task.light",
        ),
    )

    remember(
        sent,
        "explicit queue override to heavy",
        process_light_job.apply_async(
            args=("light-code-heavy-queue",),
            kwargs={"seconds": 1},
            queue="heavy",
        ),
    )


def send_priority_examples(sent):
    priorities = [0, 2, 9, 5, 10, 1]

    for index, priority in enumerate(priorities, start=1):
        remember(
            sent,
            f"critical job {index} priority={priority}",
            process_critical_job.apply_async(
                args=(f"critical-{index}",),
                kwargs={"seconds": 2},
                priority=priority,
            ),
        )


def wait_for_results(sent):
    print("\nResults:")

    for title, task_id in sent:
        result = AsyncResult(task_id, app=app)
        print(f"\n{title}")
        pprint(result.get(timeout=60, propagate=False))


def main():
    parser = argparse.ArgumentParser(description="Send queue routing examples.")
    parser.add_argument("--wait", action="store_true", help="Wait for results.")
    parser.add_argument(
        "--priority-demo",
        action="store_true",
        help="Send only critical queue tasks with different priorities.",
    )
    args = parser.parse_args()

    sent = []

    if args.priority_demo:
        send_priority_examples(sent)
    else:
        send_regular_examples(sent)

    if args.wait:
        wait_for_results(sent)
    else:
        print("\nTasks were sent. Check worker logs and RabbitMQ queues.")


if __name__ == "__main__":
    main()
