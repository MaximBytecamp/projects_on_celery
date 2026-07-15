import argparse
from pprint import pprint

from app.tasks.emails import send_welcome_email
from app.tasks.payments import charge_customer
from app.tasks.reports import build_sales_report


def main():
    parser = argparse.ArgumentParser(description="Send production project demo tasks.")
    parser.add_argument("--wait", action="store_true", help="Wait for task results.")
    args = parser.parse_args()

    sent = [
        (
            "welcome email",
            send_welcome_email.delay(42, "student@example.com"),
        ),
        (
            "payment charge",
            charge_customer.delay("payment-prod-demo-1001", 42, 1990),
        ),
        (
            "sales report",
            build_sales_report.delay("weekly-sales", days=7),
        ),
    ]

    for title, result in sent:
        print(f"{title}: {result.id}")

    if not args.wait:
        return

    print("\nResults:")
    for title, result in sent:
        print(f"\n{title}")
        pprint(result.get(timeout=60, propagate=False))


if __name__ == "__main__":
    main()
