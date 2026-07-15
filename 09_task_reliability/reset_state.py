from pathlib import Path


for filename in ("reliability_state.sqlite3",):
    path = Path(filename)
    if path.exists():
        path.unlink()
        print(f"deleted {filename}")

print("state reset")
