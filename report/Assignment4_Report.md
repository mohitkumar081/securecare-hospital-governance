# Assignment 4 Report — Privacy, Trust & the CIA Triad in Modern Information Systems

**Course:** Information Security (CS-3002)  
**Student:** [Your Name] · **Roll No:** [Your Roll No] · **Section:** [Your Section]  
**Submitted to:** [Instructor name]

---

## 1. Introduction and Pre-Assignment Learning

Privacy has evolved from Warren and Brandeis's 1890 "right to be let alone", through the
"reasonable expectation of privacy" test in *Katz v. United States* (1967), the third-party
doctrine, and the digital-era corrections in *United States v. Jones* (2012), *Riley v.
California* (2014) and *Carpenter v. United States* (2016). Modern frameworks such as
HIPAA (1996), GDPR (2018), CCPA (2020) and CPRA (2023) turn those expectations into
legal duties: the individual must be told what is collected, must have choices, and the
organisation must be accountable. The RSA 2024 session by Ronald and Caitlin Sarian
summarises today's privacy as **trust, transparency and choices**, and recommends a
lean-data approach with GDPR/CCPA as the baseline, data-protection impact assessments,
and real-time compliance dashboards.

This project applies those ideas to a community hospital moving from paper to digital
records. The built Streamlit dashboard processes the minimum necessary patient data,
masks identifiers by default, encrypts raw fields, restricts every action by role, and
records an append-only audit trail of who accessed what and why.

## 2. System Overview — CIA Layers

```mermaid
flowchart TB
    U[User: Admin / Doctor / Receptionist] --> L[Login + PBKDF2 hash verification + Consent banner]
    L --> R[RBAC permission check: rbac.py]
    R --> C[Layer 1 - CONFIDENTIALITY\nMasking, Fernet encryption]
    C --> I[Layer 2 - INTEGRITY\nValidation, CHECK constraints, append-only logs]
    I --> A[Layer 3 - AVAILABILITY\ntry/except, CSV backup, uptime & sync footer]
    A --> D[(SQLite: hospital.db\nusers / patients / logs / settings)]
```

Plain-text fallback of the same three-layer design:

```
User -> Login/Consent -> RBAC gate
          |  CONFIDENTIALITY : pseudonyms, redaction, Fernet, PBKDF2
          |  INTEGRITY       : validation + constraints + audit log
          |  AVAILABILITY    : error handling + CSV export + uptime footer
          v  SQLite: users | patients | logs | settings
```

## 3. Implementation of the CIA Triad

### 3.1 Confidentiality
- Credentials are stored as salted PBKDF2-HMAC-SHA256 hashes (`security.py`), not
  plaintext; login uses constant-time comparison.
- RBAC (`rbac.py`) gives Admin full access, Doctor anonymised-only access and
  Receptionist add/edit access with no viewing of names, contacts or diagnoses.
  Permissions are re-checked in code (`require()`), not only hidden in the UI.
- Masking converts names to `ANON_1021`, contacts to `XXX-XXX-4592` and diagnoses to
  `[REDACTED]` (`anonymize_all()` in `database.py`).
- Bonus: raw fields are additionally encrypted with Fernet; the Admin-only decrypt
  button is itself logged.

### 3.2 Integrity
- Every login, failed login, view, anonymisation, update, export, consent, retention
  and error event is appended to `logs` with user id, role, timestamp and details
  (`audit.py`). There is no UI to edit or delete log rows.
- SQLite `CHECK` constraints limit roles, consent values and field lengths; foreign
  keys are enabled; all queries are parameterised.
- `validate_patient()` is called in both the UI and the data layer. Updating a record
  clears its anonymised and encrypted columns so stale masked data cannot persist.

### 3.3 Availability
- Every database call is wrapped in `safe()` with `try/except`; users get a clear
  error and can retry instead of a crashed app.
- Indexed queries keep the dashboard responsive; CSV download buttons provide
  recovery copies of patient data and the audit log.
- The footer and sidebar display system uptime and last database synchronisation time.
- All stored timestamps use the local machine timezone (SQLite `localtime`), so a record
  created today is never shown with yesterday's UTC date.

## 4. GDPR Alignment

| GDPR principle / right | How the system implements it |
|---|---|
| Lawfulness, fairness, transparency (Art. 5(1)(a)) | Consent banner states the purpose before any processing |
| Purpose limitation & data minimisation (Art. 5(1)(b),(c)) | Masked-by-default views; receptionists see no identifiers |
| Accuracy (Art. 5(1)(d)) | Validated inputs and audited updates |
| Storage limitation (Art. 5(1)(e)) | Retention timer, next-check countdown and purge |
| Integrity and confidentiality (Art. 5(1)(f), Art. 32) | PBKDF2, Fernet, RBAC, constraints |
| Accountability (Art. 5(2), Art. 30) | Append-only processing log exportable as CSV |
| Right of access / erasure (Art. 15 / 17) | Admin export and retention-purge workflow |
| CCPA/CPRA: right to know and control | Transparent notice and role-controlled disclosure |

## 5. Screenshots

Real captures from the running dashboard are in `screenshots/` and are embedded
in `Assignment4_Report.pdf` (generated by `generate_report.py`).

- **Figure 2** — `01_login.png`: consent notice, secure sign-in and colourful CIA hero cards.
- **Figure 3** — `02_signup.png`: role-controlled Sign Up form with password-strength indicator.
- **Figure 4** — `03_anonymisation.png`: Admin anonymisation with masked preview.
- **Figure 5** — `04_audit_log.png`: Admin integrity audit log with timestamped actions.

## 6. Demonstration Workflow (for the 2–3 minute optional video)

1. Accept consent → log in as `Alice_recep` → add a record → show the queue hides identifiers.
2. Log in as `Dr. Bob` → show anonymised records only.
3. Log in as `admin` → anonymise data → reveal raw and Fernet-decrypted fields.
4. Open the audit log, filter it and export CSV; show the live activity chart and retention timer.

**Optional demo video link (Google Drive):** [paste link here]

## 7. Bonus Features Included (+2)

Reversible Fernet encryption · live activity graphs (5-second refresh) · user consent
banner · data retention timer and purge.

## 8. Rubric Coverage

| Component | Marks | Where addressed |
|---|---|---|
| Privacy & GDPR compliance | 20 | Sections 1, 4; consent/retention features |
| Confidentiality | 20 | Section 3.1; `security.py`, `rbac.py` |
| Integrity | 20 | Section 3.2; `audit.py`, `database.py` |
| Availability | 15 | Section 3.3; `safe()`, CSV, footer |
| Dashboard design | 10 | Streamlit tabs per role |
| Documentation & screenshots | 10 | This report + 3 screenshots |
| Presentation/demo | 5 | Optional video link above |

## 9. Conclusion

The dashboard demonstrates that privacy is not a single control but a layered design:
the same patient record is hidden by default, locked behind roles, encrypted when
revealed, and accompanied by evidence of every access. Those layers map directly to
the CIA Triad and to the GDPR duties of transparency, minimisation and accountability.
