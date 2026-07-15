import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


DB_PATH = Path("reliability_state.sqlite3")


def connect():
    connection = sqlite3.connect(DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    return connection


def init_db():
    with connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                idempotency_key TEXT,
                business_key TEXT NOT NULL,
                customer_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                task_id TEXT NOT NULL,
                duplicate INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS payments_idempotency_key_uq
            ON payments (idempotency_key)
            WHERE idempotency_key IS NOT NULL
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                label TEXT NOT NULL,
                task_id TEXT NOT NULL,
                event TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def record_event(label, task_id, event, payload=None):
    init_db()

    with connect() as connection:
        connection.execute(
            """
            INSERT INTO events (label, task_id, event, payload_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (label, task_id, event, json.dumps(payload or {}), now_iso()),
        )


def record_non_idempotent_payment(business_key, customer_id, amount, task_id):
    init_db()

    with connect() as connection:
        cursor = connection.execute(
            """
            INSERT INTO payments (
                idempotency_key,
                business_key,
                customer_id,
                amount,
                task_id,
                duplicate,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (None, business_key, customer_id, amount, task_id, 0, now_iso()),
        )

    return {
        "payment_id": cursor.lastrowid,
        "business_key": business_key,
        "duplicate": False,
    }


def record_idempotent_payment(idempotency_key, customer_id, amount, task_id):
    init_db()

    with connect() as connection:
        existing = connection.execute(
            "SELECT * FROM payments WHERE idempotency_key = ?",
            (idempotency_key,),
        ).fetchone()

        if existing is not None:
            return {
                "payment_id": existing["id"],
                "idempotency_key": idempotency_key,
                "duplicate": True,
                "first_task_id": existing["task_id"],
            }

        cursor = connection.execute(
            """
            INSERT INTO payments (
                idempotency_key,
                business_key,
                customer_id,
                amount,
                task_id,
                duplicate,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                idempotency_key,
                idempotency_key,
                customer_id,
                amount,
                task_id,
                0,
                now_iso(),
            ),
        )

    return {
        "payment_id": cursor.lastrowid,
        "idempotency_key": idempotency_key,
        "duplicate": False,
        "first_task_id": task_id,
    }


def list_payments():
    init_db()

    with connect() as connection:
        rows = connection.execute("SELECT * FROM payments ORDER BY id").fetchall()

    return [dict(row) for row in rows]


def list_events():
    init_db()

    with connect() as connection:
        rows = connection.execute("SELECT * FROM events ORDER BY id").fetchall()

    events = []
    for row in rows:
        event = dict(row)
        event["payload"] = json.loads(event.pop("payload_json"))
        events.append(event)

    return events
