from tasks import fail_task, slow_add, wait_and_return
from task_store import save_task_ids


def main():
    sent = {
        "successful": slow_add.delay(2, 3).id,
        "slow": wait_and_return.delay("finished after sleep", seconds=5).id,
        "failed": fail_task.delay("intentional failure").id,
    }

    save_task_ids(sent)

    for label, task_id in sent.items():
        print(f"{label}: {task_id}")

    print("\nTask ids saved to .task_ids.json")


if __name__ == "__main__":
    main()
