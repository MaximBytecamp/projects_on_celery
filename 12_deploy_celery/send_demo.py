import argparse
from pprint import pprint

from tasks import process_order, scheduled_heartbeat


def main():
    parser = argparse.ArgumentParser(description="Send demo tasks to deployed Celery.")
    parser.add_argument("--wait", action="store_true", help="Wait for results.")
    args = parser.parse_args()

    sent = [
        ("process order 1001", process_order.delay(1001, amount=1490)),
        ("process order 1002", process_order.delay(1002, amount=2790)),
        ("manual heartbeat", scheduled_heartbeat.delay()),
    ]

    for title, result in sent:
        print(f"{title}: {result.id}")

    if not args.wait:
        return

    print("\nResults:")
    for title, result in sent:
        print(f"\n{title}")
        pprint(result.get(timeout=30, propagate=False))


if __name__ == "__main__":
    main()
