import argparse
from pprint import pprint

from celery import chain, chord, group

from tasks import (
    build_batch_report,
    calculate_order_total,
    format_order_result,
    load_order,
    notify_report_ready,
)


def print_result(title, result, wait):
    print(f"\n{title}")
    print(f"root task id: {result.id}")

    if wait:
        print("result:")
        pprint(result.get(timeout=60, propagate=False))


def run_chain(wait):
    workflow = chain(
        load_order.s(1001),
        calculate_order_total.s(),
        format_order_result.s("chain-demo"),
    )

    result = workflow.apply_async()
    print_result("chain: load -> calculate -> format", result, wait)


def run_group(wait):
    order_ids = [1001, 1002, 1003, 1004]
    workflow = group(
        chain(
            load_order.s(order_id),
            calculate_order_total.s(),
        )
        for order_id in order_ids
    )

    result = workflow.apply_async()

    print("\ngroup: calculate totals in parallel")
    print(f"group id: {result.id}")

    if wait:
        print("results:")
        pprint(result.get(timeout=60, propagate=False))


def run_chord(wait):
    order_ids = [1001, 1002, 1003, 1004]
    header = [
        chain(
            load_order.s(order_id),
            calculate_order_total.s(),
        )
        for order_id in order_ids
    ]
    workflow = chord(header, build_batch_report.s("chord-orders"))

    result = workflow.apply_async()
    print_result("chord: parallel totals -> report callback", result, wait)


def run_complex(wait):
    order_ids = [1001, 1002, 1003, 1004, 1005]
    header = group(
        chain(
            load_order.s(order_id),
            calculate_order_total.s(),
        )
        for order_id in order_ids
    )
    workflow = chain(
        chord(header, build_batch_report.s("complex-orders")),
        notify_report_ready.s("ops@example.com"),
    )

    result = workflow.apply_async()
    print_result("complex: group of chains -> chord callback -> notify", result, wait)


def main():
    parser = argparse.ArgumentParser(description="Run Celery Canvas examples.")
    parser.add_argument("--chain", action="store_true", help="Run chain example.")
    parser.add_argument("--group", action="store_true", help="Run group example.")
    parser.add_argument("--chord", action="store_true", help="Run chord example.")
    parser.add_argument("--complex", action="store_true", help="Run complex workflow.")
    parser.add_argument("--all", action="store_true", help="Run all examples.")
    parser.add_argument("--wait", action="store_true", help="Wait for results.")
    args = parser.parse_args()

    if args.all or args.chain:
        run_chain(args.wait)
    if args.all or args.group:
        run_group(args.wait)
    if args.all or args.chord:
        run_chord(args.wait)
    if args.all or args.complex:
        run_complex(args.wait)

    if not any((args.all, args.chain, args.group, args.chord, args.complex)):
        parser.print_help()


if __name__ == "__main__":
    main()
