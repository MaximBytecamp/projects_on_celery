import argparse
import time
from statistics import mean

from tasks import leaky_task, long_task, payload_task, short_task


def make_payload(size_kb):
    chunk = "x" * 1024
    return {
        "size_kb": size_kb,
        "chunks": [chunk for _ in range(size_kb)],
    }


def send_tasks(args):
    if args.scenario == "short":
        return [short_task.delay(index) for index in range(args.count)]

    if args.scenario == "long":
        return [long_task.delay(index, args.seconds) for index in range(args.count)]

    if args.scenario == "payload":
        payload = make_payload(args.payload_kb)
        return [payload_task.delay(index, payload) for index in range(args.count)]

    if args.scenario == "leak":
        payload = make_payload(args.payload_kb)
        return [leaky_task.delay(index, payload) for index in range(args.count)]

    raise ValueError(f"Unknown scenario: {args.scenario}")


def wait_for_results(results, timeout):
    values = []

    for result in results:
        values.append(result.get(timeout=timeout, propagate=False))

    return values


def print_summary(args, results, values, sent_at, finished_at):
    duration = finished_at - sent_at
    throughput = len(results) / duration if duration else 0

    print("\nBenchmark summary")
    print(f"scenario: {args.scenario}")
    print(f"tasks: {len(results)}")
    print(f"duration_sec: {duration:.3f}")
    print(f"throughput_tasks_per_sec: {throughput:.2f}")

    if values and isinstance(values[0], dict):
        rss_values = [value["rss_mb"] for value in values if "rss_mb" in value]
        if rss_values:
            print(f"avg_worker_rss_mb: {mean(rss_values):.2f}")
            print(f"max_worker_rss_mb: {max(rss_values):.2f}")


def main():
    parser = argparse.ArgumentParser(description="Run Celery performance benchmarks.")
    parser.add_argument(
        "--scenario",
        choices=("short", "long", "payload", "leak"),
        default="short",
    )
    parser.add_argument("--count", type=int, default=100, help="Number of tasks.")
    parser.add_argument(
        "--seconds",
        type=float,
        default=3,
        help="Duration for long tasks.",
    )
    parser.add_argument(
        "--payload-kb",
        type=int,
        default=128,
        help="Payload size for payload/leak scenarios.",
    )
    parser.add_argument("--wait", action="store_true", help="Wait for results.")
    parser.add_argument("--timeout", type=int, default=120, help="Result timeout.")
    args = parser.parse_args()

    sent_at = time.perf_counter()
    results = send_tasks(args)
    send_finished_at = time.perf_counter()

    print(f"sent {len(results)} tasks in {send_finished_at - sent_at:.3f} seconds")

    if not args.wait:
        print("Tasks were sent. Run with --wait to measure end-to-end duration.")
        return

    values = wait_for_results(results, args.timeout)
    finished_at = time.perf_counter()
    print_summary(args, results, values, sent_at, finished_at)


if __name__ == "__main__":
    main()
