from pathlib import Path


EVENTS_FILE = Path("data/beat_events.jsonl")


def main():
    if EVENTS_FILE.exists():
        EVENTS_FILE.unlink()
        print(f"deleted {EVENTS_FILE}")
    else:
        print(f"{EVENTS_FILE} does not exist")


if __name__ == "__main__":
    main()
