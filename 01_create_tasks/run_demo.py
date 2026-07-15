import argparse
from pprint import pprint

from celery_app import app
from tasks import add, build_user_card, inspect_request, multiply, safe_divide, say_hello


def send_and_print(title, signature):
    async_result = signature.apply_async()

    print(f"\n{title}")
    print(f"task_id: {async_result.id}")
    print("result:")
    pprint(async_result.get(timeout=10))


def main():
    parser = argparse.ArgumentParser(description="Run Celery task examples.")
    parser.add_argument(
        "--eager",
        action="store_true",
        help="Run tasks in the current process without Redis and worker.",
    )
    args = parser.parse_args()

    if args.eager:
        app.conf.task_always_eager = True
        app.conf.task_store_eager_result = True

    send_and_print("1. Regular task without arguments", say_hello.s())
    send_and_print("2. Task with positional arguments", add.s(2, 3))
    send_and_print(
        "3. Task with arguments and return value",
        build_user_card.s(name="Mila", age=29, city="Moscow"),
    )
    send_and_print("4. Named task", multiply.s(6, 7))
    send_and_print("5. Bound task with access to self", inspect_request.s("demo payload"))
    send_and_print("6. Bound task returns its own task_id", safe_divide.s(10, 2))


if __name__ == "__main__":
    main()
