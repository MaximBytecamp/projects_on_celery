from pprint import pprint

from celery_app import app


def main():
    keys = [
        "broker_url",
        "result_backend",
        "task_serializer",
        "result_serializer",
        "accept_content",
        "worker_prefetch_multiplier",
        "result_expires",
    ]

    config = {key: app.conf.get(key) for key in keys}
    pprint(config)


if __name__ == "__main__":
    main()
