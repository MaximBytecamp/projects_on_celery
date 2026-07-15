import argparse
from datetime import datetime, timedelta, timezone
from pprint import pprint

from tasks import build_report, echo_arguments, send_email


def remember(sent, title, async_result):
    sent.append((title, async_result))
    print(f"{title}: {async_result.id}")


def send_general_examples(sent):
    remember(
        sent,
        "delay with args and kwargs",
        echo_arguments.delay("created via delay", amount=3),
    )

    remember(
        sent,
        "apply_async with args and kwargs",
        echo_arguments.apply_async(
            args=("created via apply_async",),
            kwargs={"amount": 5, "source": "demo"},
        ),
    )

    remember(
        sent,
        "apply_async with countdown",
        echo_arguments.apply_async(args=("run after countdown",), countdown=10),
    )

    eta = datetime.now(timezone.utc) + timedelta(seconds=15)
    remember(
        sent,
        "apply_async with eta",
        echo_arguments.apply_async(args=("run at eta",), eta=eta),
    )

    remember(
        sent,
        "apply_async with expires",
        echo_arguments.apply_async(args=("short lived task",), countdown=10, expires=5),
    )

    remember(
        sent,
        "send to emails queue",
        send_email.apply_async(
            kwargs={"email": "student@example.com", "subject": "Welcome"},
            queue="emails",
        ),
    )

    remember(
        sent,
        "send by routing_key",
        send_email.apply_async(
            kwargs={"email": "route@example.com", "subject": "Routing key demo"},
            exchange="demo.tasks",
            routing_key="task.email",
        ),
    )


def send_report_priority_examples(sent):
    priorities = [0, 9, 3, 10, 1]

    for index, priority in enumerate(priorities, start=1):
        remember(
            sent,
            f"report {index} with priority={priority}",
            build_report.apply_async(
                kwargs={"report_id": index, "seconds": 2},
                queue="reports",
                priority=priority,
            ),
        )


def main():
    parser = argparse.ArgumentParser(description="Send Celery task examples.")
    parser.add_argument(
        "--wait",
        action="store_true",
        help="Wait for task results after sending.",
    )
    parser.add_argument(
        "--reports-only",
        action="store_true",
        help="Send only report tasks with different priorities.",
    )
    args = parser.parse_args()

    sent = []

    if args.reports_only:
        send_report_priority_examples(sent)
    else:
        send_general_examples(sent)
        send_report_priority_examples(sent)

    if not args.wait:
        print("\nTasks were sent. Check the worker logs and RabbitMQ queues.")
        return

    print("\nResults:")
    for title, result in sent:
        print(f"\n{title}")
        pprint(result.get(timeout=30))


if __name__ == "__main__":
    main()
