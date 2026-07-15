import os
import time

from celery_app import app


ORDERS = {
    1001: {"order_id": 1001, "customer": "Mila", "items": [1200, 350, 450]},
    1002: {"order_id": 1002, "customer": "Anton", "items": [700, 900]},
    1003: {"order_id": 1003, "customer": "Nika", "items": [150, 150, 150]},
    1004: {"order_id": 1004, "customer": "Oleg", "items": [2500]},
    1005: {"order_id": 1005, "customer": "Lena", "items": [400, 600, 800]},
}


@app.task
def load_order(order_id):
    time.sleep(1)
    order = ORDERS[order_id].copy()
    order["worker_pid"] = os.getpid()
    return order


@app.task
def calculate_order_total(order):
    time.sleep(1)
    return {
        "order_id": order["order_id"],
        "customer": order["customer"],
        "total": sum(order["items"]),
        "items_count": len(order["items"]),
        "worker_pid": os.getpid(),
    }


@app.task
def format_order_result(total_info, label):
    return {
        "label": label,
        "message": (
            f"Order {total_info['order_id']} for {total_info['customer']} "
            f"costs {total_info['total']}"
        ),
        "total_info": total_info,
        "worker_pid": os.getpid(),
    }


@app.task
def build_batch_report(order_totals, report_name):
    total_revenue = sum(order["total"] for order in order_totals)

    return {
        "report_name": report_name,
        "orders_count": len(order_totals),
        "total_revenue": total_revenue,
        "orders": order_totals,
        "worker_pid": os.getpid(),
    }


@app.task
def notify_report_ready(report, email):
    return {
        "email": email,
        "subject": f"Report is ready: {report['report_name']}",
        "orders_count": report["orders_count"],
        "total_revenue": report["total_revenue"],
        "report": report,
        "worker_pid": os.getpid(),
    }
