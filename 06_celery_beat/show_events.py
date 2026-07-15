import argparse
import json
import time
from pathlib import Path


EVENTS_FILE = Path("data/beat_events.jsonl")


def read_events(limit):
    if not EVENTS_FILE.exists():
        return []

    lines = EVENTS_FILE.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines[-limit:]]


def print_events(limit):
    events = read_events(limit)

    if not events:
        print("No events yet.")
        return

    for event in events:
        print(
            f"{event['created_at']} | {event['event']} | "
            f"task_id={event['task_id']} | payload={event['payload']}"
        )


def main():
    parser = argparse.ArgumentParser(description="Show events created by beat tasks.")
    parser.add_argument("--limit", type=int, default=10, help="How many events to show.")
    parser.add_argument("--watch", action="store_true", help="Refresh every 5 seconds.")
    args = parser.parse_args()

    while True:
        print_events(args.limit)

        if not args.watch:
            break

        print("-" * 80)
        time.sleep(5)


if __name__ == "__main__":
    main()
