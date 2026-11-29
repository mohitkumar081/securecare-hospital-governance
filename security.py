"""
security.py
===========
Confidentiality helpers for the GDPR mini Hospital Management System.

Covers the first core requirement:
  * irreversible hashing with hashlib (PBKDF2 for passwords, SHA-256 for IDs)
  * reversible encryption with Fernet (bonus feature)
  * deterministic masking / anonymisation of patient identifiers
  * input validation used as an integrity control

NOTE FOR THE DEMO: the Fernet key is kept in `secret.key` next to the app so
the demo works on any machine. In a real system the key must come from an
environment variable or a proper secret manager, never from the source tree.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

BASE_DIR = Path(__file__).resolve().parent
KEY_PATH = BASE_DIR / "secret.key"
PBKDF2_ITERATIONS = 240_000


# ---------------------------------------------------------------------------
# 1. Hashing (hashlib) - one-way, used for credentials and irreversible IDs
# ---------------------------------------------------------------------------
def hash_password(password: str) -> str:
    """Return a salted PBKDF2-HMAC-SHA256 password hash (never store plaintext)."""
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return "pbkdf2_sha256${}${}${}".format(
        PBKDF2_ITERATIONS,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, stored: str) -> bool:
    """Constant-time verification of a password against a stored PBKDF2 hash."""
    try:
        algorithm, iterations, salt_b64, digest_b64 = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, int(iterations)
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def hash_identifier(value: str) -> str:
    """One-way SHA-256 digest, useful when an identifier must never be revealed."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# 2. Fernet encryption (bonus) - reversible, for authorised admin decryption
# ---------------------------------------------------------------------------
def load_or_create_key(path: Path = KEY_PATH) -> bytes:
    """Load the Fernet key from disk/env, creating it once on first run."""
    env_key = os.environ.get("HOSPITAL_FERNET_KEY")
    if env_key:
        return env_key.encode("utf-8")
    if path.exists():
        return path.read_bytes().strip()
    key = Fernet.generate_key()
    path.write_bytes(key)
    return key


def get_cipher() -> Fernet:
    return Fernet(load_or_create_key())


def encrypt_text(value: str) -> str:
    """Encrypt a sensitive field; returns a url-safe Fernet token."""
    if value is None or value == "":
        return ""
    return get_cipher().encrypt(str(value).encode("utf-8")).decode("ascii")


def decrypt_text(token: str | None) -> str:
    """Decrypt a Fernet token. Returns an explanatory string if it is invalid."""
    if not token:
        return "[not encrypted]"
    try:
        return get_cipher().decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError, TypeError):
        return "[decryption failed - invalid token]"


# ---------------------------------------------------------------------------
# 3. Masking / anonymisation (core confidentiality requirement)
# ---------------------------------------------------------------------------
def mask_name(patient_id: int) -> str:
    """Patient name -> ANON_1021 style pseudonym."""
    return f"ANON_{int(patient_id):04d}"


def mask_contact(contact: str) -> str:
    """Contact -> XXX-XXX-4592 (only the last four digits survive)."""
    digits = re.sub(r"\D", "", contact or "")
    tail = digits[-4:] if len(digits) >= 4 else digits.rjust(4, "0")
    return f"XXX-XXX-{tail}"


def mask_diagnosis(_diagnosis: str) -> str:
    """Diagnosis -> fully redacted in every non-admin view."""
    return "[REDACTED]"


# ---------------------------------------------------------------------------
# 4. Integrity controls - validation before any write
# ---------------------------------------------------------------------------
def validate_patient(name: str, contact: str, diagnosis: str) -> tuple[bool, str]:
    """Return (is_valid, message). Used by the UI *and* by the data layer."""
    name = (name or "").strip()
    contact = (contact or "").strip()
    diagnosis = (diagnosis or "").strip()
    if not name or len(name) > 120:
        return False, "Name is required and must be at most 120 characters."
    if not re.fullmatch(r"[0-9+\-() ]{7,40}", contact):
        return False, "Contact must be 7-40 characters using digits, +, -, (, ) or spaces."
    if not diagnosis or len(diagnosis) > 300:
        return False, "Diagnosis is required and must be at most 300 characters."
    return True, ""


if __name__ == "__main__":
    demo_hash = hash_password("doc123")
    print("PBKDF2 hash:", demo_hash[:60], "...")
    print("Verified   :", verify_password("doc123", demo_hash))
    token = encrypt_text("0300-1234567")
    print("Fernet     :", token[:40], "...")
    print("Decrypted  :", decrypt_text(token))
    print("Masking    :", mask_name(1021), mask_contact("0300-123-4592"), mask_diagnosis("Flu"))
