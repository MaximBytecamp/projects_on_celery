import json
from pathlib import Path


TASK_IDS_FILE = Path(".task_ids.json")


def save_task_ids(task_ids):
    TASK_IDS_FILE.write_text(json.dumps(task_ids, indent=2), encoding="utf-8")


def load_task_ids():
    if not TASK_IDS_FILE.exists():
        return {}

    return json.loads(TASK_IDS_FILE.read_text(encoding="utf-8"))
