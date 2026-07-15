import os
import resource
import time

from celery_app import app


LEAK_BUCKET = []


def rss_mb():
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss

    if os.uname().sysname == "Darwin":
        return usage / 1024 / 1024

    return usage / 1024


@app.task
def short_task(index):
    return {
        "index": index,
        "kind": "short",
        "pid": os.getpid(),
        "rss_mb": rss_mb(),
    }


@app.task
def long_task(index, seconds=3):
    time.sleep(seconds)

    return {
        "index": index,
        "kind": "long",
        "seconds": seconds,
        "pid": os.getpid(),
        "rss_mb": rss_mb(),
    }


@app.task
def payload_task(index, payload):
    chunks = payload["chunks"]
    total_bytes = sum(len(chunk) for chunk in chunks)

    return {
        "index": index,
        "kind": "payload",
        "payload_kb": total_bytes // 1024,
        "chunks": len(chunks),
        "pid": os.getpid(),
        "rss_mb": rss_mb(),
    }


@app.task
def leaky_task(index, payload):
    LEAK_BUCKET.append(payload)
    chunks = payload["chunks"]
    total_bytes = sum(len(chunk) for chunk in chunks)

    return {
        "index": index,
        "kind": "leak",
        "payload_kb": total_bytes // 1024,
        "leak_bucket_size": len(LEAK_BUCKET),
        "pid": os.getpid(),
        "rss_mb": rss_mb(),
    }
