"""
database.py
Lightweight SQLite persistence layer for InboxFlow AI.
Stores processed-email metadata for the dashboard/analytics view.
"""

import sqlite3
from datetime import datetime
from contextlib import contextmanager

from config import DB_FILE


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    """Create the email_logs table if it doesn't already exist."""
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS email_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                gmail_id TEXT UNIQUE,
                thread_id TEXT,
                sender TEXT,
                subject TEXT,
                snippet TEXT,
                category TEXT,
                priority TEXT,
                intent TEXT,
                ai_reply TEXT,
                reply_sent INTEGER DEFAULT 0,
                processed_at TEXT
            )
            """
        )


def log_email(record: dict):
    """Insert or update a processed-email record (idempotent on gmail_id)."""
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO email_logs
                (gmail_id, thread_id, sender, subject, snippet, category,
                 priority, intent, ai_reply, reply_sent, processed_at)
            VALUES (:gmail_id, :thread_id, :sender, :subject, :snippet, :category,
                    :priority, :intent, :ai_reply, :reply_sent, :processed_at)
            ON CONFLICT(gmail_id) DO UPDATE SET
                category=excluded.category,
                priority=excluded.priority,
                intent=excluded.intent,
                ai_reply=excluded.ai_reply,
                reply_sent=excluded.reply_sent,
                processed_at=excluded.processed_at
            """,
            record,
        )


def mark_reply_sent(gmail_id: str):
    with get_conn() as conn:
        conn.execute(
            "UPDATE email_logs SET reply_sent = 1 WHERE gmail_id = ?", (gmail_id,)
        )


def already_processed(gmail_id: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            "SELECT 1 FROM email_logs WHERE gmail_id = ?", (gmail_id,)
        )
        return cur.fetchone() is not None


def fetch_all_logs():
    with get_conn() as conn:
        cur = conn.execute("SELECT * FROM email_logs ORDER BY processed_at DESC")
        return [dict(row) for row in cur.fetchall()]


def get_stats():
    """Aggregate counts used by the dashboard."""
    with get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) FROM email_logs").fetchone()[0]
        by_category = conn.execute(
            "SELECT category, COUNT(*) as cnt FROM email_logs GROUP BY category"
        ).fetchall()
        by_priority = conn.execute(
            "SELECT priority, COUNT(*) as cnt FROM email_logs GROUP BY priority"
        ).fetchall()
        replies_sent = conn.execute(
            "SELECT COUNT(*) FROM email_logs WHERE reply_sent = 1"
        ).fetchone()[0]

    return {
        "total": total,
        "by_category": {row["category"]: row["cnt"] for row in by_category},
        "by_priority": {row["priority"]: row["cnt"] for row in by_priority},
        "replies_sent": replies_sent,
    }


def now_iso():
    return datetime.now().isoformat(timespec="seconds")
