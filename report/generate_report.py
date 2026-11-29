"""
generate_report.py
==================
Creates the 5-page Assignment 4 PDF report.
The CIA diagram is drawn and the three dashboard screenshots are embedded
from the screenshots/ folder. Fill in your name/roll number and the optional
demo-video link before submission.

Usage:  python report/generate_report.py
Output: report/Assignment4_Report.pdf
"""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as RLImage, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
    Spacer, Table, TableStyle,
)
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib.utils import ImageReader

HERE = Path(__file__).resolve().parent
OUT = HERE / "Assignment4_Report.pdf"

# Register a Unicode-capable font available on Windows, with Helvetica fallback.
BODY = "Helvetica"
BOLD = "Helvetica-Bold"
try:
    pdfmetrics.registerFont(TTFont("SegoeUI", r"C:\Windows\Fonts\segoeui.ttf"))
    pdfmetrics.registerFont(TTFont("SegoeUI-Bold", r"C:\Windows\Fonts\segoeuib.ttf"))
    BODY, BOLD = "SegoeUI", "SegoeUI-Bold"
except Exception:
    pass

styles = getSampleStyleSheet()
title_style = ParagraphStyle("TitleX", parent=styles["Title"], fontName=BOLD, fontSize=20, spaceAfter=8)
h2_style = ParagraphStyle("H2X", parent=styles["Heading2"], fontName=BOLD, fontSize=13,
                          textColor=colors.HexColor("#1F4E79"), spaceBefore=10, spaceAfter=5)
h3_style = ParagraphStyle("H3X", parent=styles["Heading3"], fontName=BOLD, fontSize=11,
                          textColor=colors.HexColor("#2E75B6"), spaceBefore=6, spaceAfter=3)
body_style = ParagraphStyle("BodyX", parent=styles["BodyText"], fontName=BODY, fontSize=9.2,
                            leading=13, alignment=TA_LEFT, spaceAfter=5)
small_style = ParagraphStyle("SmallX", parent=body_style, fontSize=8.2, leading=11)
center_style = ParagraphStyle("CenterX", parent=body_style, alignment=TA_CENTER)


def p(text, style=body_style):
    return Paragraph(text, style)


def bullets(items):
    return [p(f"• {item}") for item in items]


def section(title, paragraphs):
    return [p(title, h2_style)] + paragraphs


def table(data, widths, header=True, font_size=8):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("FONTNAME", (0, 0), (-1, -1), BODY),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#9DC3E6")),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        style += [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), BOLD),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EAF2F8")]),
        ]
    t.setStyle(TableStyle(style))
    return t


def cia_diagram():
    d = Drawing(450, 235)
    boxes = [
        (10, 190, 430, 34, "#1F4E79", "USER  ->  LOGIN + CONSENT  ->  RBAC GATE"),
        (10, 143, 430, 34, "#2E75B6", "LAYER 1  CONFIDENTIALITY : masking, Fernet encryption, PBKDF2"),
        (10, 96, 430, 34, "#548235", "LAYER 2  INTEGRITY : validation, CHECK constraints, append-only logs"),
        (10, 49, 430, 34, "#BF8F00", "LAYER 3  AVAILABILITY : try/except, CSV backup, uptime + sync footer"),
        (10, 2, 430, 34, "#404040", "SQLITE  hospital.db : users | patients | logs | settings"),
    ]
    for x, y, w, h, color, label in boxes:
        d.add(Rect(x, y, w, h, fillColor=colors.HexColor(color), strokeColor=None, rx=5, ry=5))
        d.add(String(x + 12, y + 12, label, fillColor=colors.white,
                     fontName=BOLD, fontSize=9))
    for y in (183, 136, 89, 42):
        d.add(String(215, y, "▼", fillColor=colors.HexColor("#1F4E79"), fontSize=10))
    return d


def screenshot_box(number, caption):
    """Use the real capture when present; keep a labelled box as fallback."""
    path = HERE.parent / "screenshots" / f"{number:02d}_{caption.split()[0].lower()}.png"
    if not path.exists():
        candidates = sorted((HERE.parent / "screenshots").glob(f"{number:02d}_*.png"))
        path = candidates[0] if candidates else None
    if path and path.exists():
        iw, ih = ImageReader(str(path)).getSize()
        width = 355
        height = width * ih / iw
        return KeepTogether([
            RLImage(str(path), width=width, height=height),
            p(f"Figure {number + 1}: {caption}", small_style),
            Spacer(1, 10),
        ])
    t = Table(
        [[p(f"[ SCREENSHOT {number} — {caption} ]", center_style)]],
        colWidths=[450], rowHeights=[85],
    )
    t.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#7F7F7F")),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F2F2F2")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return KeepTogether([t, Spacer(1, 6)])


story = []

# ---------------------------------------------------------------- Page 1
story += [
    p("Assignment 4 — Privacy, Trust & the CIA Triad", title_style),
    p("GDPR-Compliant Mini Hospital Management System", h3_style),
    p("Information Security (CS-3002) · Student: [Your Name] · Roll No: [Your Roll No] · Section: [Your Section]", small_style),
    Spacer(1, 4),
]
story += section("1. Introduction and Pre-Assignment Learning", [
    p("Privacy evolved from the 1890 'right to be let alone' (Warren and Brandeis), through the "
      "'reasonable expectation of privacy' test in Katz (1967) and the third-party doctrine, to "
      "digital-era corrections in Jones (2012), Riley (2014) and Carpenter (2016). Modern laws — "
      "HIPAA (1996), GDPR (2018), CCPA (2020) and CPRA (2023) — turn these expectations into "
      "legal duties of notice, choice and accountability."),
    p("The RSA 2024 session 'Privacy Past and Present: A Father-Daughter Dive into Data Privacy "
      "Evolution' describes privacy today as <b>trust, transparency and choices</b>, and recommends "
      "a lean-data approach, GDPR/CCPA as a baseline, privacy impact assessments and real-time "
      "compliance dashboards. This project applies those lessons to a community hospital digitising "
      "paper records: collect the minimum, hide identifiers by default, encrypt what is revealed, "
      "restrict actions by role and log every access."),
])
story += section("2. System Overview — CIA Layers", [
    p("The dashboard is a Streamlit front end over SQLite with three tables for the assignment "
      "(users, patients, logs) plus a settings table for GDPR retention state. Requests pass "
      "through a login/consent gate and a role check before reaching the data layer."),
    cia_diagram(),
    p("Figure 1: Layered CIA design — each request passes confidentiality, integrity and "
      "availability controls before reaching storage.", small_style),
])
story.append(PageBreak())

# ---------------------------------------------------------------- Page 2
story += section("3. Implementation of the CIA Triad", [])
story += [p("3.1 Confidentiality", h3_style)]
story += bullets([
    "Passwords are salted PBKDF2-HMAC-SHA256 hashes (240,000 iterations) with constant-time "
    "verification; the sample plaintext credentials exist only for the demo login.",
    "RBAC: Admin sees raw and anonymised data; Doctor sees anonymised data only; Receptionist "
    "can add/edit but sees no names, contacts or diagnoses. Permissions are re-checked in code.",
    "Masking turns names into ANON_1021, contacts into XXX-XXX-4592 and diagnoses into [REDACTED].",
    "Bonus: raw fields are Fernet-encrypted; the Admin-only reveal is itself written to the log.",
])
story += [p("3.2 Integrity", h3_style)]
story += bullets([
    "Every login, failed login, view, anonymisation, update, export, consent and retention event "
    "is appended to the logs table with user, role, timestamp and details. No UI can edit or delete a log.",
    "SQLite CHECK constraints restrict roles, consent values and field lengths; foreign keys are on "
    "and all queries are parameterised.",
    "validate_patient() runs in both the UI and the data layer; editing a record clears its masked "
    "and encrypted fields so stale derived data cannot survive.",
])
story += [p("3.3 Availability", h3_style)]
story += bullets([
    "Every database call is wrapped in try/except; errors show a recoverable message instead of crashing.",
    "Indexed queries keep views responsive; CSV downloads back up patient data and the audit log.",
    "A footer and sidebar show uptime and the last database synchronisation time.",
    "All stored timestamps use the local machine timezone (SQLite localtime), so records "
    "created today are never displayed with yesterday's UTC date.",
])
story += section("4. GDPR Alignment", [
    table([
        ["GDPR principle / right", "Implementation in this system"],
        ["Transparency & lawfulness (Art. 5(1)(a))", "Consent banner states purpose before processing"],
        ["Minimisation (Art. 5(1)(c))", "Masked-by-default views; no identifiers for receptionists"],
        ["Storage limitation (Art. 5(1)(e))", "Retention timer, countdown and purge of expired records"],
        ["Integrity & confidentiality (Art. 32)", "PBKDF2, Fernet, RBAC, database constraints"],
        ["Accountability (Art. 5(2), Art. 30)", "Append-only processing log, exportable as CSV"],
        ["Access & erasure (Art. 15 / 17)", "Admin export and retention-purge workflow"],
        ["CCPA/CPRA right to know & control", "Transparent notice and role-controlled disclosure"],
    ], [175, 275]),
])
story.append(PageBreak())

# ---------------------------------------------------------------- Page 3
story += section("5. Screenshots", [
    p("Captured from the running dashboard (<font face='Courier'>streamlit run app.py</font>).", small_style),
    screenshot_box(1, "Login page with the consent notice and secure access form"),
    screenshot_box(2, "Sign Up form for role-controlled account requests"),
])
story.append(PageBreak())

# ---------------------------------------------------------------- Page 4
story += section("5. Screenshots (continued)", [
    screenshot_box(3, "Admin anonymisation tab with masked preview and confirmation"),
    screenshot_box(4, "Admin integrity audit log with timestamped actions"),
])
story.append(PageBreak())

# ---------------------------------------------------------------- Page 5
story += section("6. Demonstration Workflow (optional 2–3 minute video)", [
    p("1. Accept consent → log in as Alice_recep → add a record → show that the queue hides identifiers."),
    p("2. Log in as Dr. Bob → show anonymised records only (raw fields never loaded)."),
    p("3. Log in as admin → anonymise data → reveal raw and Fernet-decrypted fields."),
    p("4. Open the audit log, filter and export CSV; show the live activity chart and retention timer."),
    p("Video link (Google Drive): [paste link here]", small_style),
])
story += section("7. Bonus Features Included (+2)", [
    p("Reversible Fernet encryption · real-time activity graphs (5-second refresh) · user consent "
      "banner · data retention timer with purge."),
])
story += section("8. Rubric Coverage", [
    table([
        ["Component", "Marks", "Where addressed"],
        ["Privacy & GDPR compliance", "20", "Sections 1 & 4; consent, minimisation, retention"],
        ["Confidentiality implementation", "20", "Section 3.1; security.py, rbac.py"],
        ["Integrity (logging & validation)", "20", "Section 3.2; audit.py, database.py"],
        ["Availability & reliability", "15", "Section 3.3; safe(), CSV export, footer"],
        ["Dashboard functionality & design", "10", "Role-specific Streamlit tabs"],
        ["Documentation & screenshots", "10", "This report and four screenshots"],
        ["Presentation / demo / video", "5", "Optional video link on page 5"],
        ["TOTAL", "100", ""],
    ], [150, 45, 255]),
])
story += section("9. Conclusion", [
    p("The dashboard shows that privacy is a layered design rather than one control: the same patient "
      "record is hidden by default, locked behind roles, encrypted when revealed, and accompanied by "
      "evidence of every access. These layers map directly to the CIA Triad and to the GDPR duties of "
      "transparency, minimisation and accountability. Future work would move the audit log to "
      "write-once storage and manage the Fernet key through a secret manager rather than a local file."),
    Spacer(1, 10),
    p("Files submitted: app.py, database.py, security.py, audit.py, rbac.py, hospital.db, "
      "Assignment4.ipynb, requirements.txt, this report and screenshots.", small_style),
])

doc = SimpleDocTemplate(
    str(OUT), pagesize=A4,
    leftMargin=30 * mm, rightMargin=30 * mm, topMargin=22 * mm, bottomMargin=20 * mm,
    title="Assignment 4 Report - GDPR Hospital Management System",
    author="CS-3002 Student",
)
doc.build(story)
print("Created:", OUT)
