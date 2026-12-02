"""
audit.py
========
Integrity component: every meaningful user action is written to `logs` with the
actor's id, username, role, action type, timestamp and free-text details.

The audit trail is append-only from the application's point of view: there is
no UI or API to edit or delete a log row. Only the Admin role can read it.
"""

from __future__ import annotations

import sqlite3

from database import db, local_now


def log_action(
    user: dict | None,
    action: str,
    details: str = "",
    conn: sqlite3.Connection | None = None,
) -> bool:
    """
    Append one audit entry. Never raises: logging must not take down the app.
    `user` may be None for pre-login events (e.g. a failed login attempt).
    """
    try:
        if conn is not None:
            _insert(conn, user, action, details)
            return True
        with db() as own_conn:
            _insert(own_conn, user, action, details)
        return True
    except sqlite3.Error:
        return False


def _insert(conn: sqlite3.Connection, user: dict | None, action: str, details: str) -> None:
    conn.execute(
        """INSERT INTO logs (user_id, username, role, action, details, timestamp)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            user.get("user_id") if user else None,
            user.get("username") if user else "anonymous",
            user.get("role") if user else "unauthenticated",
            action,
            str(details)[:500],
            local_now(),
        ),
    )


def fetch_logs(limit: int = 500) -> list[dict]:
    """Admin-only reader (the UI enforces the role before calling this)."""
    with db() as conn:
        rows = conn.execute(
            """SELECT log_id, user_id, username, role, action, timestamp, details
               FROM logs ORDER BY log_id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def activity_by_day() -> list[dict]:
    """Aggregate audit events per calendar day for the live activity graph."""
    with db() as conn:
        rows = conn.execute(
            """SELECT date(timestamp) AS day, COUNT(*) AS events
               FROM logs GROUP BY date(timestamp) ORDER BY day"""
        ).fetchall()
        return [dict(r) for r in rows]


def activity_by_action() -> list[dict]:
    with db() as conn:
        rows = conn.execute(
            """SELECT action, COUNT(*) AS events FROM logs
               GROUP BY action ORDER BY events DESC"""
        ).fetchall()
        return [dict(r) for r in rows]
