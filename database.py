"""
database.py
===========
SQLite persistence layer for the Assignment 4 hospital dashboard.

Design notes
------------
* `users.password` stores a PBKDF2 hash, never the plaintext sample passwords.
* `patients` keeps the raw columns required by the assignment AND extra
  anonymised_* columns (masking) plus enc_* columns (Fernet reversible bonus).
* `logs` is the tamper-evident activity trail required for integrity.
* `settings` stores GDPR retention preferences and sync timestamps.
* All writes are parameterised (no string interpolation) to avoid SQL injection.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from security import (
    encrypt_text,
    hash_password,
    mask_contact,
    mask_diagnosis,
    mask_name,
    validate_patient,
    verify_password,
)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "hospital.db"

# The clinic runs in Pakistan time. SQLite's datetime('now','localtime') follows
# the server clock, which is UTC on Streamlit Cloud, so timestamps were showing
# the wrong hour after deployment. All stored times are generated here instead.
try:
    from zoneinfo import ZoneInfo

    CLINIC_TZ = ZoneInfo("Asia/Karachi")
except Exception:  # pragma: no cover - fallback for stripped-down environments
    CLINIC_TZ = timezone(timedelta(hours=5))


def local_now() -> str:
    """Current clinic time as a SQLite-friendly string."""
    return datetime.now(CLINIC_TZ).strftime("%Y-%m-%d %H:%M:%S")


def local_today() -> str:
    """Current clinic date, used by the retention cutoff."""
    return datetime.now(CLINIC_TZ).strftime("%Y-%m-%d")


# Backwards-compatible alias for code that imported the private helper.
_local_now = local_now


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    username     TEXT NOT NULL UNIQUE,
    password     TEXT NOT NULL,              -- PBKDF2 hash, not plaintext
    role         TEXT NOT NULL CHECK (role IN ('admin', 'doctor', 'receptionist')),
    created_at   TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS patients (
    patient_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name                 TEXT NOT NULL CHECK (length(name) <= 120),
    contact              TEXT NOT NULL CHECK (length(contact) <= 40),
    diagnosis            TEXT NOT NULL CHECK (length(diagnosis) <= 300),
    anonymized_name      TEXT,
    anonymized_contact   TEXT,
    anonymized_diagnosis TEXT,
    enc_name             TEXT,              -- Fernet ciphertext (bonus)
    enc_contact          TEXT,
    enc_diagnosis        TEXT,
    consent_given        INTEGER NOT NULL DEFAULT 0 CHECK (consent_given IN (0, 1)),
    date_added           TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS logs (
    log_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id   INTEGER,
    username  TEXT,
    role      TEXT,
    action    TEXT NOT NULL,
    timestamp TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    details   TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS settings (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON logs(timestamp);
CREATE INDEX IF NOT EXISTS idx_patients_date  ON patients(date_added);
"""

# Credentials from the assignment PDF; hashed on first run.
SEED_USERS = [
    ("admin", "admin123", "admin"),
    ("Dr. Bob", "doc123", "doctor"),
    ("Alice_recep", "rec123", "receptionist"),
]

SEED_PATIENTS = [
    ("Jonathan Miller", "0300-123-4592", "Hypertension"),
    ("Sara Ahmed", "0300-987-1123", "Type 2 Diabetes"),
    ("Michael Chen", "0300-555-7788", "Asthma"),
    ("Emily Carter", "0300-444-9021", "Post-op monitoring"),
]


# ---------------------------------------------------------------------------
# Connection helpers
# ---------------------------------------------------------------------------
def connect() -> sqlite3.Connection:
    """Open one connection with row access and FK enforcement enabled."""
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db():
    """Transaction context manager: commit on success, rollback on error."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _migrate_timestamps_to_local(conn: sqlite3.Connection) -> None:
    """One-time fix for databases written with SQLite's UTC datetime('now')."""
    if conn.execute(
        "SELECT 1 FROM settings WHERE key = 'timestamps_localized'"
    ).fetchone():
        return

    offset = int(datetime.now(CLINIC_TZ).utcoffset().total_seconds())
    shift = f"{offset:+d} seconds"

    for table, column in (
        ("users", "created_at"),
        ("patients", "date_added"),
        ("logs", "timestamp"),
        ("settings", "updated_at"),
    ):
        conn.execute(
            f"UPDATE {table} SET {column} = datetime({column}, ?) "
            f"WHERE {column} IS NOT NULL",
            (shift,),
        )

    for key in ("last_sync", "last_retention_check"):
        conn.execute(
            """UPDATE settings SET value = datetime(value, ?)
               WHERE key = ? AND value LIKE '____-__-__ __:__:__'""",
            (shift, key),
        )
        conn.execute(
            """UPDATE settings SET value = datetime(value, ?)
               WHERE key = ? AND value LIKE '____-__-__T__:__:__'""",
            (shift, key),
        )

    conn.execute(
        """INSERT OR REPLACE INTO settings (key, value, updated_at)
           VALUES ('timestamps_localized', '1', ?)""",
        (local_now(),),
    )


def init_db() -> None:
    """Create tables, seed users and demo patients, set GDPR defaults."""
    with db() as conn:
        conn.executescript(SCHEMA)
        _migrate_timestamps_to_local(conn)

        # Migration for databases created before the sign-up form was added.
        existing_columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
        if "full_name" not in existing_columns:
            conn.execute("ALTER TABLE users ADD COLUMN full_name TEXT")
        if "email" not in existing_columns:
            conn.execute("ALTER TABLE users ADD COLUMN email TEXT")

        for username, password, role in SEED_USERS:
            exists = conn.execute(
                "SELECT 1 FROM users WHERE username = ?", (username,)
            ).fetchone()
            if not exists:
                conn.execute(
                    "INSERT INTO users (username, password, role, created_at) VALUES (?, ?, ?, ?)",
                    (username, hash_password(password), role, local_now()),
                )

        if conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0] == 0:
            for name, contact, diagnosis in SEED_PATIENTS:
                ok, _ = validate_patient(name, contact, diagnosis)
                if ok:
                    conn.execute(
                        "INSERT INTO patients (name, contact, diagnosis, date_added) VALUES (?, ?, ?, ?)",
                        (name, contact, diagnosis, local_now()),
                    )

        defaults = {
            "retention_days": "30",
            "last_retention_check": local_now(),
            "last_sync": local_now(),
            "consent_notice": "Personal data is processed for hospital care only. "
            "It is minimised, encrypted and audited. You may request access or erasure.",
        }
        for key, value in defaults.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                (key, value),
            )


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
def authenticate(username: str, password: str) -> dict | None:
    """Return the user row as a dict when credentials are valid, else None."""
    with db() as conn:
        row = conn.execute(
            "SELECT user_id, username, password, role, full_name, email FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()
    if row and verify_password(password or "", row["password"]):
        return dict(row)
    return None


def create_user(username: str, password: str, role: str, full_name: str, email: str) -> int:
    """
    Self-registration used by the Sign Up form.
    Only non-admin roles may be requested; an administrator must exist already.
    """
    username = (username or "").strip()
    full_name = (full_name or "").strip()
    email = (email or "").strip()
    if len(username) < 3 or len(username) > 40:
        raise ValueError("Username must be 3-40 characters.")
    if role not in ("doctor", "receptionist"):
        raise ValueError("Self-registration is limited to Doctor and Receptionist roles.")
    if len(password or "") < 8:
        raise ValueError("Password must be at least 8 characters.")
    if not full_name or len(full_name) > 120:
        raise ValueError("Full name is required and must be at most 120 characters.")
    if "@" not in email or len(email) > 120:
        raise ValueError("A valid email address is required.")
    with db() as conn:
        if conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
            raise ValueError("That username is already registered.")
        cur = conn.execute(
            """INSERT INTO users (username, password, role, full_name, email, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (username, hash_password(password), role, full_name, email, local_now()),
        )
        return int(cur.lastrowid)


# ---------------------------------------------------------------------------
# Patient CRUD and anonymisation
# ---------------------------------------------------------------------------
def fetch_patients(limit: int = 500) -> list[dict]:
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM patients ORDER BY date_added DESC, patient_id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        _touch_sync(conn)
        return [dict(r) for r in rows]


def add_patient(name: str, contact: str, diagnosis: str, consent: bool = True) -> int:
    ok, message = validate_patient(name, contact, diagnosis)
    if not ok:
        raise ValueError(message)
    with db() as conn:
        cur = conn.execute(
            """INSERT INTO patients
               (name, contact, diagnosis, consent_given, date_added)
               VALUES (?, ?, ?, ?, ?)""",
            (
                name.strip(),
                contact.strip(),
                diagnosis.strip(),
                int(bool(consent)),
                local_now(),
            ),
        )
        _touch_sync(conn)
        return int(cur.lastrowid)


def update_patient(patient_id: int, name: str, contact: str, diagnosis: str) -> bool:
    ok, message = validate_patient(name, contact, diagnosis)
    if not ok:
        raise ValueError(message)
    with db() as conn:
        cur = conn.execute(
            """UPDATE patients
               SET name = ?, contact = ?, diagnosis = ?,
                   anonymized_name = NULL, anonymized_contact = NULL,
                   anonymized_diagnosis = NULL,
                   enc_name = NULL, enc_contact = NULL, enc_diagnosis = NULL
               WHERE patient_id = ?""",
            (name.strip(), contact.strip(), diagnosis.strip(), patient_id),
        )
        _touch_sync(conn)
        return cur.rowcount > 0


def anonymize_all() -> dict:
    """
    Mask every patient and additionally encrypt the raw fields with Fernet.
    Masking satisfies the core requirement; Fernet is the reversible bonus.
    """
    with db() as conn:
        rows = conn.execute("SELECT patient_id, name, contact, diagnosis FROM patients").fetchall()
        for row in rows:
            conn.execute(
                """UPDATE patients
                   SET anonymized_name = ?, anonymized_contact = ?,
                       anonymized_diagnosis = ?,
                       enc_name = ?, enc_contact = ?, enc_diagnosis = ?
                   WHERE patient_id = ?""",
                (
                    mask_name(row["patient_id"]),
                    mask_contact(row["contact"]),
                    mask_diagnosis(row["diagnosis"]),
                    encrypt_text(row["name"]),
                    encrypt_text(row["contact"]),
                    encrypt_text(row["diagnosis"]),
                    row["patient_id"],
                ),
            )
        _touch_sync(conn)
        return {
            "masked": len(rows),
            "encrypted": len(rows),
            "remaining_raw": conn.execute(
                "SELECT COUNT(*) FROM patients WHERE anonymized_name IS NULL"
            ).fetchone()[0],
        }


def patient_ids() -> list[int]:
    with db() as conn:
        return [r[0] for r in conn.execute("SELECT patient_id FROM patients ORDER BY patient_id")]


# ---------------------------------------------------------------------------
# Settings, retention and sync
# ---------------------------------------------------------------------------
def get_setting(key: str, default: str = "") -> str:
    with db() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default


def set_setting(key: str, value: str) -> None:
    with db() as conn:
        conn.execute(
            """INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?)
               ON CONFLICT(key) DO UPDATE SET value = excluded.value,
               updated_at = excluded.updated_at""",
            (key, str(value), local_now()),
        )


def _touch_sync(conn: sqlite3.Connection) -> None:
    now = local_now()
    conn.execute(
        """INSERT INTO settings (key, value, updated_at) VALUES ('last_sync', ?, ?)
           ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at""",
        (now, now),
    )


def run_retention_check(retention_days: int) -> int:
    """Delete records older than the retention window (GDPR storage limitation)."""
    if retention_days < 1:
        raise ValueError("Retention period must be at least 1 day.")
    cutoff = (datetime.now(CLINIC_TZ) - timedelta(days=int(retention_days))).strftime("%Y-%m-%d")
    with db() as conn:
        cur = conn.execute(
            "DELETE FROM patients WHERE date(date_added) < ?",
            (cutoff,),
        )
        now = local_now()
        conn.execute(
            """INSERT INTO settings (key, value, updated_at) VALUES ('last_retention_check', ?, ?)
               ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at""",
            (now, now),
        )
        _touch_sync(conn)
        return cur.rowcount


def export_csv(table: str = "patients") -> str:
    """Return a CSV string for the backup/export availability requirement."""
    allowed = {"patients", "logs"}
    if table not in allowed:
        raise ValueError("Only patients and logs may be exported.")
    import csv
    import io

    with db() as conn:
        rows = conn.execute(f"SELECT * FROM {table}").fetchall()  # table name validated above
        names = [row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=names)
    writer.writeheader()
    for row in rows:
        writer.writerow({name: row[name] for name in names})
    return buffer.getvalue()


def db_stats() -> dict:
    with db() as conn:
        return {
            "patients": conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0],
            "anonymized": conn.execute(
                "SELECT COUNT(*) FROM patients WHERE anonymized_name IS NOT NULL"
            ).fetchone()[0],
            "encrypted": conn.execute(
                "SELECT COUNT(*) FROM patients WHERE enc_name IS NOT NULL"
            ).fetchone()[0],
            "users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "logs": conn.execute("SELECT COUNT(*) FROM logs").fetchone()[0],
            "last_sync": get_setting("last_sync"),
        }


if __name__ == "__main__":
    init_db()
    print("Database ready at:", DB_PATH)
    print(db_stats())
