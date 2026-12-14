
import sqlite3

from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parents[2]

DB_PATH = BASE_DIR / "agent_tasks.db"

def get_connection():

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    return connection

def initialize_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_tasks (

                task_id TEXT PRIMARY KEY,

                user_request TEXT NOT NULL,

                explanation_draft TEXT,

                status TEXT NOT NULL,

                clinician_decision TEXT,

                created_at TEXT NOT NULL,

                reviewed_at TEXT

            )
        """)

def save_task(
    task_id: str,
    user_request: str,
    explanation_draft: str,
    status: str
):

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO agent_tasks (
                task_id,
                user_request,
                explanation_draft,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            task_id,
            user_request,
            explanation_draft,
            status,
            datetime.now(timezone.utc).isoformat()
        ))

def get_task(task_id: str):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT * FROM agent_tasks
            WHERE task_id = ?
        """, (task_id,)).fetchone()

        return dict(row) if row else None

def review_task(
    task_id: str,
    decision: str
):

    if decision not in ["approved", "rejected"]:
        raise ValueError("Invalid decision")

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE agent_tasks

            SET status = ?,
                clinician_decision = ?,
                reviewed_at = ?

            WHERE task_id = ?
            AND status = 'pending_review'
        """, (
            decision,
            decision,
            datetime.now(timezone.utc).isoformat(),
            task_id
        ))

        return cursor.rowcount == 1

initialize_database()