import json
import sqlite3
from pathlib import Path


DB_PATH = Path("demo_state.sqlite3")


def connect():
    connection = sqlite3.connect(DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    return connection


def init_db():
    with connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS attempts (
                operation_id TEXT PRIMARY KEY,
                attempts INTEGER NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS payments (
                idempotency_key TEXT PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                result_json TEXT NOT NULL
            )
            """
        )


def next_attempt(operation_id):
    init_db()

    with connect() as connection:
        row = connection.execute(
            "SELECT attempts FROM attempts WHERE operation_id = ?",
            (operation_id,),
        ).fetchone()

        if row is None:
            attempt = 1
            connection.execute(
                "INSERT INTO attempts (operation_id, attempts) VALUES (?, ?)",
                (operation_id, attempt),
            )
        else:
            attempt = row["attempts"] + 1
            connection.execute(
                "UPDATE attempts SET attempts = ? WHERE operation_id = ?",
                (attempt, operation_id),
            )

    return attempt


def create_payment_once(idempotency_key, customer_id, amount, task_id):
    init_db()

    with connect() as connection:
        row = connection.execute(
            "SELECT result_json FROM payments WHERE idempotency_key = ?",
            (idempotency_key,),
        ).fetchone()

        if row is not None:
            result = json.loads(row["result_json"])
            result["duplicate"] = True
            return result

        result = {
            "duplicate": False,
            "idempotency_key": idempotency_key,
            "customer_id": customer_id,
            "amount": amount,
            "charged": True,
            "first_task_id": task_id,
        }

        connection.execute(
            """
            INSERT INTO payments (
                idempotency_key,
                customer_id,
                amount,
                result_json
            )
            VALUES (?, ?, ?, ?)
            """,
            (idempotency_key, customer_id, amount, json.dumps(result)),
        )

    return result
