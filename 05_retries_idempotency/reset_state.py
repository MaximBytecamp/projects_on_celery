from pathlib import Path


for filename in ("demo_state.sqlite3", ".task_ids.json"):
    path = Path(filename)
    if path.exists():
        path.unlink()
        print(f"deleted {filename}")

print("state reset")
