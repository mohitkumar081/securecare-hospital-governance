"""
rbac.py
=======
Role-based access control matrix. Permissions are checked in the application
logic (not only by hiding widgets), so a doctor can never reach raw fields even
if they try to manipulate the session state.
"""

from __future__ import annotations

ROLES = ("admin", "doctor", "receptionist")

# permission -> roles that are allowed
PERMISSIONS = {
    "view_raw": {"admin"},
    "view_anonymized": {"admin", "doctor"},
    "anonymize": {"admin"},
    "decrypt": {"admin"},
    "view_audit": {"admin"},
    "export_full": {"admin"},
    "export_anonymized": {"admin", "doctor"},
    "add_record": {"admin", "receptionist"},
    "edit_record": {"admin", "receptionist"},
    "manage_retention": {"admin"},
    "view_activity": {"admin"},
}


def can(role: str | None, permission: str) -> bool:
    return role in PERMISSIONS.get(permission, set())


def require(role: str | None, permission: str) -> None:
    """Raise PermissionError when the role is not allowed - defence in depth."""
    if not can(role, permission):
        raise PermissionError(f"Role '{role}' is not allowed to '{permission}'.")


def describe() -> list[tuple[str, str, str]]:
    """Return (permission, allowed roles, denied roles) for the report/table."""
    return [
        (permission, ", ".join(sorted(allowed)), ", ".join(sorted(set(ROLES) - allowed)))
        for permission, allowed in PERMISSIONS.items()
    ]
