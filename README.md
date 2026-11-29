# SecureCare

**Hospital Information Governance Dashboard**

SecureCare is a privacy-first patient records application built with Streamlit and SQLite. It demonstrates how confidentiality, integrity and availability controls work together in a real application: users are authenticated with salted password hashes, permissions are enforced in code, sensitive values are masked or encrypted by default, and every meaningful action is written to an append-only audit trail.

The interface is a dark clinical governance console with role-specific workspaces, live activity charts, CSV backup, consent handling and a configurable data-retention timer.

---

## Architecture

```mermaid
flowchart LR
    U[Browser] --> UI[Streamlit UI<br/>app.py]

    UI --> GATE{Consent accepted?}
    GATE -->|No| NOTICE[Privacy notice<br/>processing blocked]
    GATE -->|Yes| AUTH[Authentication<br/>PBKDF2 verification]

    AUTH --> RBAC{RBAC matrix<br/>rbac.py}

    RBAC -->|Admin| A[Admin workspace<br/>records · anonymisation<br/>audit · analytics · export]
    RBAC -->|Doctor| D[Doctor workspace<br/>anonymised records only]
    RBAC -->|Receptionist| R[Reception workspace<br/>add / edit only]

    A --> DB[(SQLite<br/>hospital.db)]
    D --> DB
    R --> DB

    DB --> LOG[audit.py<br/>append-only event log]
    DB --> STATS[database.py<br/>db stats & sync]
    DB --> CSV[CSV export<br/>backup / audit]

    UI --> DESIGN[ui.py<br/>theme · cards · layout]
    UI --> FONTS[fonts.py<br/>embedded typography]

    subgraph Services
        SEC[security.py<br/>PBKDF2 · SHA-256<br/>masking · Fernet]
        RBAC
        LOG
    end
```

### Request flow

1. The browser loads the Streamlit UI and the consent gate.
2. Credentials are verified against PBKDF2 hashes stored in `users`.
3. The RBAC matrix resolves the user's role and permitted actions.
4. Each workspace queries only the columns that role is allowed to receive.
5. Writes, views, exports and administrative actions append an audit row.
6. The sidebar and footer report database health, uptime and last sync time.

---

## How the features work

### Identity and access

- Passwords are stored as `pbkdf2_sha256$240000$salt$hash`, never as plaintext.
- Verification uses `hmac.compare_digest` to avoid timing leaks.
- A central permission matrix in `rbac.py` is checked in application code, not only by hiding buttons.
- Session state holds the authenticated user and role; logout clears sensitive view flags.

### Privacy controls

- Deterministic masking converts names to `ANON_1021`, contacts to `XXX-XXX-4592`, and diagnoses to `[REDACTED]`.
- Reversible Fernet encryption stores ciphertext in `enc_name`, `enc_contact` and `enc_diagnosis`.
- Only Admin can decrypt, and every decrypt action is logged.
- Doctor and Receptionist DataFrames never contain raw name, contact or diagnosis columns.

### Integrity

- `validate_patient()` runs in both the UI and the data layer.
- SQLite `CHECK` constraints restrict roles, consent values and field lengths; foreign keys are enabled.
- Updating a patient clears derived masked and encrypted fields so stale data cannot survive.
- The `logs` table is append-only from the application's point of view: there is no edit or delete path.
- All SQL is parameterised and export table names are allow-listed.

### Availability

- Every database call is wrapped in `safe()` with `try/except`, so failures show a recoverable message.
- Date and timestamp columns are indexed for responsive filtering.
- CSV downloads provide recovery copies of patient data and audit events.
- SQLite timestamps use local time via `datetime('now','localtime')`; a one-time migration converts legacy UTC values.

### Analytics and retention

- Admin analytics charts aggregate audit events by calendar day and by action.
- The retention tab shows the configured window, the next scheduled check, and a manual purge control.
- A configurable consent notice is stored in settings and displayed before processing begins.

---

## Roles

| Role | Capabilities |
|---|---|
| **Admin** | Full access: raw and anonymised records, anonymisation, Fernet reveal, audit log, analytics, retention settings, CSV export |
| **Doctor** | Anonymised patient view and anonymised CSV export only |
| **Receptionist** | Add and update records; operational queue with non-sensitive fields only |

| Permission | Admin | Doctor | Receptionist |
|---|:---:|:---:|:---:|
| View raw identifiers | Yes | No | No |
| View anonymised records | Yes | Yes | No |
| Anonymise records | Yes | No | No |
| Decrypt Fernet fields | Yes | No | No |
| View audit log | Yes | No | No |
| Add / edit records | Yes | No | Yes |
| Export full backup | Yes | No | No |
| Export anonymised view | Yes | Yes | No |
| Manage retention | Yes | No | No |

---

## Data model

| Table | Purpose |
|---|---|
| `users` | Username, PBKDF2 hash, role, registration profile, local creation timestamp |
| `patients` | Raw fields, anonymised fields, Fernet ciphertext, consent flag, local `date_added` |
| `logs` | Append-only audit trail with actor, role, action, local timestamp and details |
| `settings` | Consent notice, retention window, last retention check and last sync timestamp |

---

## Getting started

```powershell
cd Assignment4
py -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python database.py          # creates hospital.db and secret.key, then seeds data
streamlit run app.py        # http://localhost:8501
```

Optional notebook walkthrough:

```powershell
pip install notebook
jupyter notebook Assignment4.ipynb
```

### Seed users

These accounts are created by `database.py` for local use.

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | Admin |
| `Dr. Bob` | `doc123` | Doctor |
| `Alice_recep` | `rec123` | Receptionist |

Change or remove these credentials before deploying anywhere real.

---

## Project structure

```text
Assignment4/
├── app.py                      # Streamlit pages, forms and session handling
├── database.py                 # Schema, seeding, CRUD, retention, CSV export
├── security.py                 # Hashing, masking, validation, Fernet encryption
├── audit.py                    # Audit writes and activity aggregation
├── rbac.py                     # Permission matrix and require() guard
├── ui.py                       # Design system and CSS
├── fonts.py                    # Offline embedded font
├── Assignment4.ipynb           # Commented walkthrough
├── requirements.txt
├── assets/logo.png
├── .streamlit/config.toml      # Dark theme configuration
└── report/
    ├── generate_report.py      # Rebuilds the PDF from markdown + captures
    └── Assignment4_Report.md   # Editable report source
```

---

## Configuration

- `.streamlit/config.toml` locks the application to the dark theme so screenshots and exports stay consistent.
- `secret.key` is generated locally on first run and is used by Fernet. Regenerating it invalidates existing ciphertext, which is fine for a fresh demo database.
- `hospital.db` is created automatically by `init_db()`; deleting it resets the application to seed state.
- All timestamps are stored and displayed in the machine's local timezone.

---

## Verification

```powershell
python -m py_compile app.py ui.py fonts.py database.py security.py audit.py rbac.py report/generate_report.py
python database.py
python report/generate_report.py
```

The repository has been checked for:

- Password hashing, Fernet round-trip, masking and validation
- RBAC enforcement across all three roles
- Consent, login, signup, logout and role-specific workflows
- Anonymisation, audit filtering/export, retention and CSV backup
- Sticky authentication panels and equal-height layout
- Local-time timestamps for new and migrated records

---

## Production notes

For a real deployment, move the Fernet key to a secret manager, serve over HTTPS, replace SQLite with a managed database, ship logs to write-once storage or a SIEM, add MFA, and require formal approval for role changes. The local key and seed accounts exist only to make the project runnable without infrastructure.

---

## Repository hygiene

`.gitignore` excludes generated and sensitive files:

```gitignore
hospital.db
secret.key
screenshots/
report/*.pdf
__pycache__/
.venv/
.streamlit/secrets.toml
```

Report source files (`report/*.md`, `report/generate_report.py`) remain tracked so the PDF can be rebuilt from source.
