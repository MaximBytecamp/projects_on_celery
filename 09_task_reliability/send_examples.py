import argparse
from pprint import pprint

from celery.result import AsyncResult

from celery_app import app
from tasks import (
    early_ack_job,
    graceful_long_job,
    hard_limited_job,
    idempotent_charge,
    late_ack_job,
    non_idempotent_charge,
    reliable_late_ack_job,
    soft_limited_job,
)


def remember(sent, title, async_result):
    sent.append((title, async_result.id))
    print(f"{title}: {async_result.id}")


def send_duplicate_examples(sent):
    for index in range(1, 4):
        remember(
            sent,
            f"non-idempotent duplicate {index}",
            non_idempotent_charge.delay(
                business_key="payment-raw-2001",
                customer_id=42,
                amount=1990,
            ),
        )

    for index in range(1, 4):
        remember(
            sent,
            f"idempotent duplicate {index}",
            idempotent_charge.delay(
                idempotency_key="payment-safe-2001",
                customer_id=42,
                amount=1990,
            ),
        )


def send_ack_examples(sent):
    remember(sent, "early ack long job", early_ack_job.delay("early-ack", seconds=30))
    remember(sent, "late ack long job", late_ack_job.delay("late-ack", seconds=30))
    remember(
        sent,
        "late ack reject on worker lost",
        reliable_late_ack_job.delay("reliable-late-ack", seconds=30),
    )


def send_one_ack_example(sent, kind, seconds):
    tasks_by_kind = {
        "early": ("early ack long job", early_ack_job, "early-ack"),
        "late": ("late ack long job", late_ack_job, "late-ack"),
        "reliable": (
            "late ack reject on worker lost",
            reliable_late_ack_job,
            "reliable-late-ack",
        ),
    }
    title, task, label = tasks_by_kind[kind]
    remember(sent, title, task.delay(label, seconds=seconds))


def send_limit_examples(sent):
    remember(sent, "soft time limited job", soft_limited_job.delay("soft-limit", 10))
    remember(sent, "hard time limited job", hard_limited_job.delay("hard-limit", 10))


def send_graceful_example(sent):
    remember(sent, "graceful long job", graceful_long_job.delay("graceful", 20))


def wait_for_results(sent):
    print("\nResults:")

    for title, task_id in sent:
        result = AsyncResult(task_id, app=app)
        print(f"\n{title}")
        pprint(result.get(timeout=90, propagate=False))
        print(f"status: {result.status}")


def main():
    parser = argparse.ArgumentParser(description="Send task reliability examples.")
    parser.add_argument("--duplicates", action="store_true", help="Send duplicate tasks.")
    parser.add_argument("--ack-demo", action="store_true", help="Send ack behavior tasks.")
    parser.add_argument(
        "--ack-task",
        choices=("early", "late", "reliable"),
        help="Send one selected ack task.",
    )
    parser.add_argument(
        "--seconds",
        type=int,
        default=30,
        help="Duration for --ack-task (default: 30).",
    )
    parser.add_argument("--limits", action="store_true", help="Send time limit tasks.")
    parser.add_argument(
        "--graceful",
        action="store_true",
        help="Send one long task for graceful shutdown demo.",
    )
    parser.add_argument("--wait", action="store_true", help="Wait for task results.")
    args = parser.parse_args()

    sent = []

    if args.duplicates:
        send_duplicate_examples(sent)
    if args.ack_demo:
        send_ack_examples(sent)
    if args.ack_task:
        send_one_ack_example(sent, args.ack_task, args.seconds)
    if args.limits:
        send_limit_examples(sent)
    if args.graceful:
        send_graceful_example(sent)

    if not sent:
        parser.print_help()
        return

    if args.wait:
        wait_for_results(sent)
    else:
        print("\nTasks were sent. Check worker logs and inspect_state.py.")


if __name__ == "__main__":
    main()
