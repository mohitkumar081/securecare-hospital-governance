"""
app.py
======
GDPR-Compliant Mini Hospital Management System — Information Security CS-3002
Assignment 4: Privacy, Trust & the CIA Triad in Modern Information Systems.

Run with:  streamlit run app.py

CIA mapping
-----------
Confidentiality : PBKDF2 password hashing, RBAC, masking, audited Fernet reveal
Integrity       : append-only audit log, DB CHECK constraints, input validation
Availability    : try/except around every DB call, CSV backup, uptime/sync footer

Bonus (+2)      : reversible Fernet encryption, live activity charts,
                  consent banner, data retention timer/purge
"""

from __future__ import annotations

import sqlite3
import time
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

from audit import activity_by_action, activity_by_day, fetch_logs, log_action
from database import (
    add_patient,
    anonymize_all,
    authenticate,
    create_user,
    db_stats,
    export_csv,
    fetch_patients,
    get_setting,
    init_db,
    patient_ids,
    run_retention_check,
    set_setting,
    update_patient,
)
from rbac import can, describe, require
from security import decrypt_text
from ui import auth_hero, apply_theme, eyebrow, footer, metric_card, page_header, section_label

LOGO = Path(__file__).resolve().parent / "assets" / "logo.png"

st.set_page_config(
    page_title="SecureCare | Hospital Information Governance",
    page_icon=str(LOGO) if LOGO.exists() else None,
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_theme()


# ---------------------------------------------------------------------------
# Session state and shared helpers
# ---------------------------------------------------------------------------
DEFAULTS = {
    "user": None,
    "consent": False,
    "started_at": time.monotonic(),
    "last_sync": None,
    "show_raw": False,
    "show_decrypted": False,
    "initialised": False,
    "flash": None,
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

try:
    init_db()
    st.session_state["initialised"] = True
except sqlite3.Error as exc:
    st.error(f"Database unavailable: {exc}")
    st.stop()


def safe(label: str, fn, *args, **kwargs):
    """Availability control: no database error may take down the dashboard."""
    try:
        result = fn(*args, **kwargs)
        st.session_state["last_sync"] = get_setting("last_sync")
        return result
    except (sqlite3.Error, ValueError, PermissionError) as exc:
        st.error(f"{label} failed: {exc}")
        st.info("The database is still running. Correct the input and retry.")
        log_action(st.session_state["user"], "error", f"{label}: {exc}")
        return None


def uptime() -> str:
    return str(timedelta(seconds=int(time.monotonic() - st.session_state["started_at"])))


def role() -> str | None:
    return st.session_state["user"]["role"] if st.session_state["user"] else None


def audit(action: str, details: str = "") -> None:
    log_action(st.session_state["user"], action, details)


def flash(message: str) -> None:
    """Keep a confirmation visible across st.rerun()."""
    st.session_state["flash"] = message


def show_flash() -> None:
    message = st.session_state.pop("flash", None)
    if message:
        st.success(message)


def dataframe_view(patients: list[dict], raw: bool, decrypted: bool) -> pd.DataFrame:
    """Build the dataframe strictly from columns the caller is permitted to see."""
    df = pd.DataFrame(patients)
    if df.empty:
        return pd.DataFrame(columns=["patient_id", "date_added"])
    columns = ["patient_id"]
    if raw and can(role(), "view_raw"):
        columns += ["name", "contact", "diagnosis"]
    else:
        columns += ["anonymized_name", "anonymized_contact", "anonymized_diagnosis"]
    columns += ["date_added", "consent_given"]
    out = df[[c for c in columns if c in df.columns]].copy()
    if decrypted and can(role(), "decrypt"):
        out["decrypted_name"] = df.get("enc_name", pd.Series(dtype=str)).map(decrypt_text)
        out["decrypted_contact"] = df.get("enc_contact", pd.Series(dtype=str)).map(decrypt_text)
        out["decrypted_diagnosis"] = df.get("enc_diagnosis", pd.Series(dtype=str)).map(decrypt_text)
    return out


def anonymized_view(patients: list[dict]) -> pd.DataFrame:
    """Doctor-safe view: anonymised columns only, never the raw columns."""
    df = pd.DataFrame(patients)
    columns = ["patient_id", "anonymized_name", "anonymized_contact", "anonymized_diagnosis", "date_added"]
    if df.empty:
        return pd.DataFrame(columns=columns)
    return df[[c for c in columns if c in df.columns]].copy()


# ---------------------------------------------------------------------------
# Sidebar — brand, live status and session controls
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        '<div class="sidebar-brand"><div class="sidebar-logo">'
        '<div class="sidebar-monogram">S</div><div>'
        '<div class="sidebar-name">SECURECARE</div>'
        '<div class="sidebar-sub">Information Governance</div>'
        '</div></div></div>',
        unsafe_allow_html=True,
    )
    st.markdown(eyebrow("System status"), unsafe_allow_html=True)
    sync = get_setting("last_sync")
    st.markdown(
        f'<div class="status-line"><span><i class="dot green"></i>Database</span><span>Online</span></div>'
        f'<div class="status-line"><span><i class="dot green"></i>Session uptime</span><span>{uptime()}</span></div>'
        f'<div class="status-line"><span><i class="dot green"></i>Last sync</span><span>{sync}</span></div>'
        f'<div class="status-line"><span><i class="dot '
        + ('green' if st.session_state['consent'] else 'amber')
        + '"></i>Consent</span><span>'
        + ('Accepted' if st.session_state['consent'] else 'Pending')
        + '</span></div>',
        unsafe_allow_html=True,
    )
    if st.button("Check database connection", width="stretch"):
        stats = safe("DB health check", db_stats)
        if stats:
            st.json(stats)
            audit("view", "Database health check")

    if st.session_state["user"]:
        st.markdown("---")
        st.markdown(
            f'**{st.session_state["user"]["username"]}**  \n'
            f'{st.session_state["user"]["role"].upper()} · authenticated session',
            unsafe_allow_html=True,
        )
        if st.button("Log out", width="stretch"):
            audit("logout", f'{st.session_state["user"]["username"]} ended the session')
            st.session_state["user"] = None
            st.session_state["show_raw"] = False
            st.session_state["show_decrypted"] = False
            st.rerun()
    else:
        with st.expander("Demo credentials"):
            st.markdown(
                "`admin` / `admin123` — Administrator  \n"
                "`Dr. Bob` / `doc123` — Doctor  \n"
                "`Alice_recep` / `rec123` — Receptionist",
                unsafe_allow_html=True,
            )
            st.caption("Stored as salted PBKDF2 hashes, never plaintext.")


# ---------------------------------------------------------------------------
# GDPR consent banner — blocks processing until the notice is accepted
# ---------------------------------------------------------------------------
if not st.session_state["consent"]:
    st.markdown(
        '<div class="consent-card">'
        '<div class="eyebrow">Privacy notice</div>'
        '<h2>Before we begin</h2>'
        '<p class="muted">'
        + get_setting(
            "consent_notice",
            "Personal data is processed for hospital care only.",
        )
        + '</p><p class="muted">Lawful, fair and transparent processing · data minimisation · '
        'storage limitation · integrity and confidentiality · accountability.</p></div>',
        unsafe_allow_html=True,
    )
    accept, decline = st.columns([1, 3])
    if accept.button("I consent", type="primary"):
        st.session_state["consent"] = True
        audit("consent", "Consent banner accepted")
        st.rerun()
    if decline.button("Not now"):
        st.warning("Processing cannot start without consent. Reload to decide again.")
        st.stop()
    st.stop()


# ---------------------------------------------------------------------------
# Authentication screen — split layout with Sign in and classy Sign Up form
# ---------------------------------------------------------------------------
if not st.session_state["user"]:
    left, right = st.columns([1.05, 0.95], gap="large")
    with left:
        st.markdown(auth_hero(), unsafe_allow_html=True)
    with right:
        st.markdown('<div class="accent-strip"></div><div class="auth-icon">SC</div>', unsafe_allow_html=True)
        st.markdown('<div class="eyebrow">Hospital access portal</div>', unsafe_allow_html=True)
        st.markdown('<div class="auth-title">Welcome back</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="auth-sub">Sign in to your role-based workspace, or request an account.</div>',
            unsafe_allow_html=True,
        )
        with st.container():
            st.markdown('<div class="panel-top"></div>', unsafe_allow_html=True)
            auth_tabs = st.tabs(["Sign in", "Create account"])

            with auth_tabs[0]:
                with st.form("login_form", clear_on_submit=True):
                    username = st.text_input("Username", placeholder="Your account username")
                    password = st.text_input("Password", type="password", placeholder="Your password")
                    st.checkbox("Keep this session active", value=True)
                    submit = st.form_submit_button("Sign in", type="primary", width="stretch")
                if submit:
                    try:
                        user = authenticate(username, password)
                    except sqlite3.Error as exc:
                        st.error(f"Login unavailable: {exc}")
                        log_action(None, "error", f"login DB error: {exc}")
                        user = None
                    if user:
                        st.session_state["user"] = user
                        audit("login", f"Authenticated as {user['role']}")
                        st.rerun()
                    else:
                        st.error("Invalid username or password. Check the demo credentials below.")
                        log_action(None, "failed_login", f"attempted username = {username!r}")
                st.markdown('<div class="auth-divider">demo accounts</div>', unsafe_allow_html=True)
                st.markdown(
                    '<div class="demo-chips">'
                    '<span class="demo-chip"><b>Admin</b> admin / admin123</span>'
                    '<span class="demo-chip"><b>Doctor</b> Dr. Bob / doc123</span>'
                    '<span class="demo-chip"><b>Reception</b> Alice_recep / rec123</span>'
                    '</div>',
                    unsafe_allow_html=True,
                )

            with auth_tabs[1]:
                st.markdown(
                    '<div class="signup-hero"><div class="signup-dots"><i></i><i></i><i></i></div>'
                    '<div class="signup-title">Request hospital access</div>'
                    '<div class="signup-sub">A few details are all we need to prepare your workspace.</div>'
                    '</div>',
                    unsafe_allow_html=True,
                )
                with st.form("signup_form", clear_on_submit=True):
                    full_name = st.text_input("Full name", placeholder="e.g. Sarah Khan")
                    email = st.text_input("Email address", placeholder="name@hospital.org")
                    new_username = st.text_input("Choose a username", placeholder="At least 3 characters")
                    requested_role = st.selectbox("Requested role", ["Receptionist", "Doctor"])
                    new_password = st.text_input("Password", type="password", placeholder="At least 8 characters")
                    confirm_password = st.text_input("Confirm password", type="password")

                    score = sum(
                        [
                            len(new_password or "") >= 8,
                            any(c.isupper() for c in new_password or ""),
                            any(c.isdigit() for c in new_password or ""),
                            any(not c.isalnum() for c in new_password or ""),
                        ]
                    )
                    st.progress(score / 4, text="Password strength")
                    agree = st.checkbox("I accept the privacy notice and processing terms")
                    signup = st.form_submit_button("Create account", type="primary", width="stretch")

                if signup:
                    if not agree:
                        st.error("Please accept the privacy notice to continue.")
                    elif new_password != confirm_password:
                        st.error("The two passwords do not match.")
                    else:
                        try:
                            new_id = create_user(
                                new_username,
                                new_password,
                                requested_role.lower(),
                                full_name,
                                email,
                            )
                            log_action(
                                None,
                                "signup",
                                f"created user_id={new_id}, role={requested_role.lower()}",
                            )
                            st.success(
                                "Account created. Switch to the Sign in tab to continue. "
                                "Administrator approval is required before clinical use."
                            )
                        except (sqlite3.Error, ValueError) as exc:
                            st.error(f"Could not create account: {exc}")
                st.markdown(
                    '<p class="small">Self-registration is limited to Receptionist and Doctor roles. '
                    'Passwords are stored as salted PBKDF2 hashes.</p>',
                    unsafe_allow_html=True,
                )
    footer(uptime(), get_setting("last_sync"), "Authentication · PBKDF2 · audit enabled")
    st.stop()


user = st.session_state["user"]
current_role = user["role"]
stats = db_stats()
st.session_state["last_sync"] = stats["last_sync"]
page_header(
    "Hospital Operations Dashboard",
    "GDPR-compliant patient records · Privacy, Trust and the CIA Triad",
    current_role,
)
show_flash()


# ---------------------------------------------------------------------------
# ADMIN WORKSPACE
# ---------------------------------------------------------------------------
if current_role == "admin":
    tabs = st.tabs(
        ["Overview", "Patient Records", "Anonymisation", "Audit Log",
         "Analytics", "Retention", "Export"]
    )

    with tabs[0]:
        section_label("Practice summary")
        st.markdown(
            '<div class="card-grid">'
            + metric_card("Patient records", stats["patients"], "Active records in care", "cyan")
            + metric_card("Anonymised", stats["anonymized"], "Masked identifiers", "yellow")
            + metric_card("Fernet encrypted", stats["encrypted"], "Reversible encryption", "purple")
            + metric_card("Audit events", stats["logs"], "Logged user actions", "green")
            + '</div>',
            unsafe_allow_html=True,
        )

        section_label("Access control matrix")
        with st.container(border=True):
            st.dataframe(
                pd.DataFrame(describe(), columns=["Permission", "Allowed roles", "Denied roles"]),
                hide_index=True,
                width="stretch",
            )
            st.caption(
                "Administrator has full access. Doctor is limited to anonymised fields. "
                "Receptionist may add and edit records without viewing identifiers."
            )

    with tabs[1]:
        section_label("Patient records")
        left, right = st.columns(2)
        with left:
            if st.button("Hide raw identifiers" if st.session_state["show_raw"] else "Reveal raw identifiers"):
                st.session_state["show_raw"] = not st.session_state["show_raw"]
                audit("view_raw", f"raw identifiers shown = {st.session_state['show_raw']}")
                st.rerun()
        with right:
            if st.button("Hide decrypted fields" if st.session_state["show_decrypted"] else "Decrypt Fernet fields"):
                st.session_state["show_decrypted"] = not st.session_state["show_decrypted"]
                audit("decrypt", f"Fernet reveal shown = {st.session_state['show_decrypted']}")
                st.rerun()
        patients = safe("Fetch patients", fetch_patients)
        if patients is not None:
            with st.container(border=True):
                st.dataframe(
                    dataframe_view(patients, st.session_state["show_raw"], st.session_state["show_decrypted"]),
                    hide_index=True,
                    width="stretch",
                )
                st.caption(
                    "Pseudonyms are deterministic; Fernet reveal is reversible and logged. "
                    "Every view action appears in the audit log."
                )

    with tabs[2]:
        section_label("Anonymisation control")
        with st.container(border=True):
            st.markdown(
                '<p class="muted">Applies deterministic masking — name to <b>ANON_id</b>, '
                'contact to <b>XXX-XXX-4592</b>, diagnosis to <b>[REDACTED]</b> — and '
                'additionally encrypts the original fields with Fernet.</p>',
                unsafe_allow_html=True,
            )
            if st.button("Anonymise all patient records", type="primary"):
                result = safe("Anonymisation", anonymize_all)
                if result:
                    audit("anonymization", f"masked={result['masked']}, encrypted={result['encrypted']}")
                    flash(
                        f"Masked and encrypted {result['masked']} records. "
                        f"Remaining raw: {result['remaining_raw']}."
                    )
                    st.rerun()
        patients = safe("Fetch patients", fetch_patients) or []
        section_label("Anonymised preview")
        st.dataframe(anonymized_view(patients).head(5), hide_index=True, width="stretch")

    with tabs[3]:
        section_label("Integrity audit log — administrator only")
        logs = safe("Fetch audit logs", fetch_logs) or []
        logs_df = pd.DataFrame(logs)
        if not logs_df.empty:
            with st.container(border=True):
                f1, f2 = st.columns(2)
                actions = f1.multiselect("Filter by action", sorted(logs_df["action"].unique()))
                roles_filter = f2.multiselect("Filter by role", sorted(logs_df["role"].unique()))
                if actions:
                    logs_df = logs_df[logs_df["action"].isin(actions)]
                if roles_filter:
                    logs_df = logs_df[logs_df["role"].isin(roles_filter)]
                if st.button("Refresh log"):
                    audit("view_audit", "Administrator refreshed the integrity audit log")
                    st.rerun()
        st.dataframe(logs_df, hide_index=True, width="stretch")
        csv_data = safe("Build log export", export_csv, "logs")
        if csv_data and st.download_button(
            "Download audit log (CSV)", csv_data, file_name="audit_log.csv", mime="text/csv"
        ):
            audit("export", "Administrator exported audit log CSV")
            st.success("Audit log downloaded.")

    with tabs[4]:
        section_label("Live activity analytics")
        require(current_role, "view_activity")

        def render_charts() -> None:
            by_day = pd.DataFrame(activity_by_day())
            by_action = pd.DataFrame(activity_by_action())
            c1, c2 = st.columns(2)
            with c1:
                st.markdown('<div class="card-label">Actions per day</div>', unsafe_allow_html=True)
                if by_day.empty:
                    st.caption("No activity recorded yet.")
                else:
                    st.bar_chart(by_day.set_index("day")["events"], color="#0E7490")
            with c2:
                st.markdown('<div class="card-label">Events by type</div>', unsafe_allow_html=True)
                if by_action.empty:
                    st.caption("No activity recorded yet.")
                else:
                    st.bar_chart(by_action.set_index("action")["events"], color="#B98B45")

        if hasattr(st, "fragment"):
            @st.fragment(run_every="5s")
            def live_charts() -> None:
                render_charts()
            live_charts()
            st.caption("Charts refresh automatically every five seconds.")
        else:
            render_charts()
            st.caption("Charts refresh after every dashboard action.")

    with tabs[5]:
        section_label("GDPR retention and settings")
        with st.container(border=True):
            days = int(get_setting("retention_days", "30"))
            new_days = st.slider("Retention window (days)", min_value=1, max_value=365, value=days)
            if st.button("Save retention policy"):
                set_setting("retention_days", str(new_days))
                audit("retention_policy", f"Retention window set to {new_days} days")
                st.success(f"Retention policy saved: {new_days} days")
            last_check = get_setting("last_retention_check")
            if last_check:
                try:
                    due = datetime.fromisoformat(last_check) + timedelta(hours=24)
                    remaining = due - datetime.now()
                    st.markdown(
                        f'<div class="status-line" style="color:#243B53;border-color:#DCE4EC;">'
                        f'<span>Last retention check</span><span>{last_check}</span></div>'
                        f'<div class="status-line" style="color:#243B53;border-color:#DCE4EC;">'
                        f'<span>Next scheduled check</span><span>{due.isoformat(timespec="seconds")}</span></div>',
                        unsafe_allow_html=True,
                    )
                    if remaining.total_seconds() > 0:
                        hours = int(remaining.total_seconds() // 3600)
                        minutes = int((remaining.total_seconds() % 3600) // 60)
                        st.info(f"Retention timer: {hours}h {minutes}m until the next check.")
                    else:
                        st.warning("A retention check is due.")
                except ValueError:
                    st.caption("Retention timestamp is not available yet.")
            if st.button("Run retention check now", type="primary"):
                deleted = safe("Retention purge", run_retention_check, new_days)
                if deleted is not None:
                    audit("retention_purge", f"Deleted {deleted} record(s) older than {new_days} days")
                    flash(f"Purged {deleted} expired record(s).")
                    st.rerun()

    with tabs[6]:
        section_label("Backup and recovery")
        with st.container(border=True):
            choice = st.radio(
                "Select export",
                ["All patient data (raw and anonymised)", "Anonymised patient data", "Audit logs"],
            )
            patients = safe("Fetch patients", fetch_patients) or []
            if choice == "Audit logs":
                csv_data = safe("Build log export", export_csv, "logs")
                name = "hospital_audit_backup.csv"
            elif choice == "All patient data (raw and anonymised)":
                csv_data = safe("Build patient export", export_csv, "patients")
                name = "hospital_full_backup.csv"
            else:
                csv_data = anonymized_view(patients).to_csv(index=False)
                name = "hospital_anonymized_backup.csv"
            if csv_data and st.download_button(
                "Download CSV backup", csv_data, file_name=name, mime="text/csv"
            ):
                audit("export", f"Administrator exported {choice}")
                st.success("CSV backup downloaded.")


# ---------------------------------------------------------------------------
# DOCTOR WORKSPACE — anonymised data only
# ---------------------------------------------------------------------------
elif current_role == "doctor":
    tabs = st.tabs(["Anonymised Patients", "Privacy Obligations", "Export"])

    with tabs[0]:
        section_label("Clinical view")
        st.info(
            "Doctors receive pseudonyms and masked diagnoses only. "
            "Raw identifiers are never loaded into this view."
        )
        if st.button("Load anonymised records"):
            audit("view_anonymized", "Doctor opened anonymised patient view")
            st.success("View loaded and logged.")
        patients = safe("Fetch patients", fetch_patients) or []
        with st.container(border=True):
            st.dataframe(anonymized_view(patients), hide_index=True, width="stretch")
        if not any(p.get("anonymized_name") for p in patients):
            st.warning("Records are not anonymised yet. Ask the administrator to run anonymisation.")

    with tabs[1]:
        section_label("Privacy obligations")
        with st.container(border=True):
            st.markdown(
                '<p class="muted">Under GDPR you may process only the minimum data needed for care. '
                'Do not attempt to re-identify pseudonyms: decryption is an administrator-only, '
                'audited action. Every view you make is recorded in the audit log.</p>'
                '<p class="muted">Access, rectification and erasure requests are routed to the '
                'administrator through the retention workflow.</p>',
                unsafe_allow_html=True,
            )

    with tabs[2]:
        section_label("Anonymised export")
        patients = safe("Fetch patients", fetch_patients) or []
        with st.container(border=True):
            csv_data = anonymized_view(patients).to_csv(index=False)
            if st.download_button(
                "Download anonymised CSV", csv_data,
                file_name="doctor_anonymized_view.csv", mime="text/csv",
            ):
                audit("export_anonymized", "Doctor exported anonymised view")
                st.success("Anonymised CSV downloaded.")


# ---------------------------------------------------------------------------
# RECEPTIONIST WORKSPACE — add/edit only, no sensitive viewing
# ---------------------------------------------------------------------------
elif current_role == "receptionist":
    tabs = st.tabs(["Add Record", "Update Record", "Operational Queue"])

    with tabs[0]:
        section_label("Register a patient")
        st.caption("Sensitive fields may be entered but are not displayed back to this role.")
        with st.container(border=True):
            with st.form("add_patient_form", clear_on_submit=True):
                name = st.text_input("Patient name")
                contact = st.text_input("Contact number")
                diagnosis = st.text_input("Diagnosis")
                consent = st.checkbox("Patient consent recorded", value=True)
                if st.form_submit_button("Add record", type="primary"):
                    new_id = safe("Add patient", add_patient, name, contact, diagnosis, consent)
                    if new_id:
                        audit("add_record", f"Created patient_id={new_id}")
                        st.success(f"Record #{new_id} added. Sensitive values are hidden from your role.")

    with tabs[1]:
        section_label("Amend a record")
        ids = safe("List patient IDs", patient_ids) or []
        if not ids:
            st.warning("No records to update yet.")
        else:
            with st.container(border=True):
                target = st.selectbox("Patient ID", ids)
                st.caption(f"Editing record #{target}. Existing values are hidden from your role.")
                with st.form("update_patient_form", clear_on_submit=True):
                    name = st.text_input("New patient name")
                    contact = st.text_input("New contact number")
                    diagnosis = st.text_input("New diagnosis")
                    if st.form_submit_button("Save changes", type="primary"):
                        ok = safe("Update patient", update_patient, target, name, contact, diagnosis)
                        if ok:
                            audit("update", f"Updated patient_id={target}; anonymisation reset")
                            st.success(f"Record #{target} updated and logged.")

    with tabs[2]:
        section_label("Operational queue")
        st.caption("Only non-sensitive operational fields are available to this role.")
        patients = safe("Fetch patients", fetch_patients) or []
        queue = pd.DataFrame(
            [
                {
                    "patient_id": p["patient_id"],
                    "date_added": p["date_added"],
                    "anonymised": "Yes" if p.get("anonymized_name") else "No",
                    "consent": "Yes" if p.get("consent_given") else "No",
                }
                for p in patients
            ]
        )
        with st.container(border=True):
            st.dataframe(queue, hide_index=True, width="stretch")
        if st.button("Refresh queue"):
            audit("view", "Receptionist refreshed operational queue")
            st.rerun()


footer(uptime(), get_setting("last_sync"))
