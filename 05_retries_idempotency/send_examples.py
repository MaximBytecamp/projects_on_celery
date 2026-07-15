import argparse
from pprint import pprint

from tasks import (
    always_dead_task,
    auto_retry_task,
    charge_customer,
    handle_exceptions_task,
    manual_backoff_task,
    manual_retry_task,
)
from task_store import save_task_ids


def remember(sent, label, async_result):
    sent[label] = async_result.id
    print(f"{label}: {async_result.id}")
    return async_result


def send_retry_examples(sent):
    remember(sent, "manual_retry_success", manual_retry_task.delay("manual-ok", 2))
    remember(sent, "manual_retry_dead", manual_retry_task.delay("manual-dead", 10))
    remember(sent, "manual_backoff", manual_backoff_task.delay("backoff-ok", 3))
    remember(sent, "autoretry", auto_retry_task.delay("auto-ok", 2))
    remember(
        sent,
        "handled_temporary",
        handle_exceptions_task.delay("temporary-ok", mode="temporary"),
    )
    remember(
        sent,
        "handled_permanent",
        handle_exceptions_task.delay("permanent-dead", mode="permanent"),
    )
    remember(sent, "always_dead", always_dead_task.delay("always-dead"))


def send_idempotency_examples(sent):
    for index in range(1, 4):
        remember(
            sent,
            f"idempotent_charge_{index}",
            charge_customer.delay(
                idempotency_key="payment-1001",
                customer_id=42,
                amount=1990,
            ),
        )


def main():
    parser = argparse.ArgumentParser(description="Send retry and idempotency examples.")
    parser.add_argument(
        "--idempotency-only",
        action="store_true",
        help="Send only duplicated idempotent payment tasks.",
    )
    parser.add_argument("--wait", action="store_true", help="Wait for results.")
    args = parser.parse_args()

    sent = {}

    if args.idempotency_only:
        send_idempotency_examples(sent)
    else:
        send_retry_examples(sent)
        send_idempotency_examples(sent)

    save_task_ids(sent)

    if not args.wait:
        print("\nTask ids saved to .task_ids.json")
        return

    print("\nResults:")
    from celery.result import AsyncResult
    from celery_app import app

    for label, task_id in sent.items():
        print(f"\n{label}")
        pprint(AsyncResult(task_id, app=app).get(timeout=60, propagate=False))


if __name__ == "__main__":
    main()
