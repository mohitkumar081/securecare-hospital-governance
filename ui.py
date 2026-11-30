"""
ui.py
=====
Design system for SecureCare.

Dark, card-based console with a calm green accent, Plus Jakarta Sans typography,
and a focused single-card authentication experience.
"""

from __future__ import annotations

import streamlit as st

from fonts import FONT_CSS

CSS = "<style>" + FONT_CSS + r"""
:root{
  --bg:#1E2027; --panel:#25272E; --panel-2:#2C2E35; --panel-3:#32343D;
  --line:#3A3D45; --text:#EDF1F6; --muted:#9AA5B1; --dim:#6F7A87;
  --cyan:#00CACF; --yellow:#EFDA6B; --purple:#A038E6; --green:#3ED09B;
  --radius:16px;
}
html,body,[data-testid="stAppViewContainer"],[data-testid="stHeader"]{background:var(--bg);}
[data-testid="stHeader"] button{color:#CBD5E0 !important;}
.block-container{padding-top:1.8rem;padding-bottom:3rem;max-width:1480px;}

/* Typography */
h1,h2,h3,h4{font-family:'Plus Jakarta Sans','Segoe UI',sans-serif;
  font-weight:700;color:var(--text);letter-spacing:-.4px;}
h1{font-size:2.1rem !important;} h2{font-size:1.35rem !important;} h3{font-size:1.08rem !important;}
p,label,div,span,td,th,li{font-family:'Plus Jakarta Sans','Segoe UI',sans-serif;color:var(--text);}
.eyebrow{font-size:10px;letter-spacing:2.4px;text-transform:uppercase;color:var(--green);
  font-weight:800;margin-bottom:6px;}
.muted{color:var(--muted);font-size:12.5px;line-height:1.6;}
.small{color:var(--dim);font-size:11px;line-height:1.5;}

/* Sidebar */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#1A1C22 0%,#23252C 100%);
  border-right:1px solid var(--line);}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3{color:var(--text);}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] span,[data-testid="stSidebar"] li,
[data-testid="stSidebar"] .stMarkdown,[data-testid="stSidebar"] small{color:#CBD3DC !important;}
[data-testid="stSidebar"] .stTextInput input{background:#2C2E35 !important;color:var(--text) !important;
  border:1px solid #4A4E58 !important;border-radius:10px !important;}
[data-testid="stSidebar"] .stTextInput label,[data-testid="stSidebar"] .stCheckbox label{color:#DCE3EA !important;}
[data-testid="stSidebar"] .stExpander{border:1px solid var(--line);border-radius:12px;background:#24262D;}
[data-testid="stSidebar"] hr{border-color:var(--line);}
.sidebar-brand{border-bottom:1px solid var(--line);padding-bottom:14px;margin-bottom:16px;}
.sidebar-logo{display:flex;align-items:center;gap:11px;}
.sidebar-monogram{width:38px;height:38px;border-radius:11px;display:flex;align-items:center;
  justify-content:center;font-family:'Plus Jakarta Sans','Segoe UI',sans-serif;font-weight:800;font-size:18px;color:#07231A;
  background:linear-gradient(135deg,#3ED09B,#1B9C74);box-shadow:0 6px 16px rgba(62,208,155,.22);}
.sidebar-name{font-family:'Plus Jakarta Sans','Segoe UI',sans-serif;font-size:17px;font-weight:800;letter-spacing:1.6px;color:#FFFFFF;}
.sidebar-sub{font-size:9px;letter-spacing:1.9px;text-transform:uppercase;color:var(--green);margin-top:2px;font-weight:700;}
.status-line{display:flex;justify-content:space-between;gap:8px;font-size:11.5px;padding:6px 0;
  border-bottom:1px solid rgba(255,255,255,.06);}
.status-line span:last-child{color:#F2F5F8 !important;font-variant-numeric:tabular-nums;font-weight:600;}
.dot{height:7px;width:7px;border-radius:50%;display:inline-block;margin-right:7px;}
.dot.green{background:var(--green);box-shadow:0 0 8px rgba(62,208,155,.5);}
.dot.amber{background:var(--yellow);box-shadow:0 0 8px rgba(239,218,107,.4);}

/* Page header */
.page-header{display:flex;justify-content:space-between;align-items:flex-end;gap:20px;
  padding-bottom:16px;border-bottom:1px solid var(--line);margin-bottom:22px;}
.page-title{font-family:'Plus Jakarta Sans','Segoe UI',sans-serif;font-size:28px;font-weight:800;color:#FFFFFF;line-height:1.15;margin:0;}
.page-sub{color:var(--muted);font-size:12.5px;margin-top:6px;}
.role-badge{border:1px solid rgba(62,208,155,.45);color:var(--green);border-radius:999px;
  padding:7px 15px;font-size:10px;letter-spacing:1.7px;text-transform:uppercase;font-weight:800;
  white-space:nowrap;background:rgba(62,208,155,.09);}

/* Gradient metric cards */
.card-grid{display:flex;gap:14px;flex-wrap:wrap;margin-bottom:8px;}
.grad-card{flex:1;min-width:180px;border-radius:var(--radius);padding:20px 20px 18px;color:#FFFFFF;
  position:relative;overflow:hidden;box-shadow:0 10px 26px rgba(0,0,0,.22);}
.grad-card:after{content:"";position:absolute;right:-32px;top:-38px;width:120px;height:120px;
  border-radius:50%;background:rgba(255,255,255,.13);}
.grad-card .label{font-size:10.5px;letter-spacing:1.7px;text-transform:uppercase;font-weight:800;opacity:.9;}
.grad-card .value{font-family:'Plus Jakarta Sans','Segoe UI',sans-serif;font-size:32px;font-weight:800;line-height:1.1;margin-top:10px;}
.grad-card .sub{font-size:11px;opacity:.86;margin-top:4px;}
.tone-cyan{background:linear-gradient(135deg,#00CACF 0%,#008F9B 100%);}
.tone-yellow{background:linear-gradient(135deg,#EFDA6B 0%,#C8A63D 100%);color:#282313;}
.tone-yellow .sub,.tone-yellow .label{color:#3A3217;opacity:.85;}
.tone-purple{background:linear-gradient(135deg,#A038E6 0%,#6C2AB4 100%);}
.tone-green{background:linear-gradient(135deg,#3ED09B 0%,#1B8E73 100%);}

/* Authentication — one calm, centered card; the real sidebar stays the left side */
div[data-testid="stVerticalBlock"]:has(.auth-card):has(> [data-testid="stTabs"]){
  max-width:560px;max-height:calc(100vh - 60px);margin:4px auto 0;padding:16px 28px 14px !important;
  background:#23262D !important;border:1px solid #363B44 !important;
  border-radius:18px !important;box-shadow:0 18px 44px rgba(0,0,0,.28) !important;
  overflow-y:auto;overscroll-behavior:contain;scrollbar-width:thin;scrollbar-color:#3ED09B transparent;}
div[data-testid="stVerticalBlock"]:has(.auth-card):has(> [data-testid="stTabs"])::-webkit-scrollbar{width:6px;}
div[data-testid="stVerticalBlock"]:has(.auth-card):has(> [data-testid="stTabs"])::-webkit-scrollbar-thumb{
  background:linear-gradient(#3ED09B,#1B9C74);border-radius:999px;}
.auth-mark{width:32px;height:32px;border-radius:9px;display:flex;align-items:center;
  justify-content:center;font-weight:800;font-size:14px;color:#07231A;margin-bottom:8px;
  background:linear-gradient(135deg,#3ED09B 0%,#1B9C74 100%);
  box-shadow:0 8px 18px rgba(62,208,155,.18);}
.auth-card .eyebrow{color:var(--green);font-size:9px;margin-bottom:4px;}
.auth-title{font-family:'Plus Jakarta Sans','Segoe UI',sans-serif;font-size:20px;font-weight:800;
  color:#FFFFFF;line-height:1.2;margin:0;}
.auth-sub{color:var(--muted);font-size:11.5px;line-height:1.45;margin-top:4px;}
div[data-testid="stVerticalBlock"]:has(.auth-card):has(> [data-testid="stTabs"]) [role="tablist"]{
  border-bottom:1px solid var(--line);gap:22px;margin-top:8px;}
div[data-testid="stVerticalBlock"]:has(.auth-card):has(> [data-testid="stTabs"]) [role="tab"]{
  color:var(--muted) !important;font-size:12px !important;font-weight:700 !important;padding:8px 2px !important;}
div[data-testid="stVerticalBlock"]:has(.auth-card):has(> [data-testid="stTabs"]) [role="tab"][aria-selected="true"]{
  color:var(--green) !important;border-bottom-color:var(--green) !important;}
div[data-testid="stVerticalBlock"]:has(.auth-card):has(> [data-testid="stTabs"]) label{
  color:#D3DCE5 !important;font-size:11.5px !important;font-weight:600 !important;}
div[data-testid="stVerticalBlock"]:has(.auth-card):has(> [data-testid="stTabs"]) input:focus{
  border-color:var(--green) !important;box-shadow:0 0 0 2px rgba(62,208,155,.18) !important;}
div[data-testid="stVerticalBlock"]:has(.auth-card):has(> [data-testid="stTabs"]) input{
  min-height:34px !important;}
div[data-testid="stVerticalBlock"]:has(.auth-card):has(> [data-testid="stTabs"]) .stCheckbox{
  margin-top:2px !important;margin-bottom:2px !important;}
div[data-testid="stVerticalBlock"]:has(.auth-card):has(> [data-testid="stTabs"]) [data-testid="stElementContainer"]{
  margin-bottom:2px !important;}
div[data-testid="stVerticalBlock"]:has(.auth-card):has(> [data-testid="stTabs"]) [data-testid="stVerticalBlock"]{
  gap:0 !important;}
.form-note{font-size:11px;color:var(--dim);line-height:1.5;margin-top:10px;}
.auth-divider{display:flex;align-items:center;gap:10px;color:var(--dim);font-size:10px;
  letter-spacing:1.2px;text-transform:uppercase;margin:12px 0 8px;}
.auth-divider:before,.auth-divider:after{content:"";height:1px;background:var(--line);flex:1;}
.demo-list{display:flex;flex-direction:column;gap:6px;}
.demo-row{display:flex;justify-content:space-between;gap:12px;border:1px solid var(--line);
  border-radius:9px;padding:7px 11px;background:#1E2127;font-size:11px;}
.demo-row b{color:#DCE6EE;font-weight:700;}
.demo-row span{color:var(--muted);font-variant-numeric:tabular-nums;}

/* Cards, tabs, tables */
[data-testid="stContainer"]{border-radius:var(--radius) !important;border-color:var(--line) !important;
  background:var(--panel) !important;box-shadow:0 8px 22px rgba(0,0,0,.16) !important;}
.card-label{font-family:'Plus Jakarta Sans','Segoe UI',sans-serif;font-size:15px;font-weight:700;color:#FFFFFF;margin:2px 0 10px;}
[data-testid="stTabs"] [role="tablist"]{border-bottom:1px solid var(--line);gap:20px;}
[data-testid="stTabs"] [role="tab"]{color:var(--muted) !important;font-size:12.5px !important;
  font-weight:700 !important;letter-spacing:.2px;padding:11px 2px !important;}
[data-testid="stTabs"] [role="tab"][aria-selected="true"]{color:var(--cyan) !important;
  border-bottom:2px solid var(--cyan) !important;}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:12px;overflow:hidden;}
[data-testid="stDataFrame"] [role="gridcell"]{font-size:12px !important;}
[data-testid="stTable"]{border:1px solid var(--line);border-radius:12px;}

/* Inputs, buttons */
.stTextInput > div > div > input,.stSelectbox > div > div,
.stMultiSelect > div > div{background:#2C2E35 !important;color:var(--text) !important;
  border:1px solid #4A4E58 !important;border-radius:10px !important;}
.stTextInput > div > div > input:focus{border-color:var(--cyan) !important;box-shadow:0 0 0 2px rgba(0,202,207,.16) !important;}
.stCheckbox label{color:#D5DDE6 !important;}
.stSlider > div{color:var(--text) !important;}
.stButton > button{border-radius:10px !important;border:1px solid #4A4E58 !important;
  background:#2E3038 !important;color:var(--text) !important;font-size:12.5px !important;
  font-weight:700 !important;padding:9px 17px !important;min-height:40px;}
.stButton > button:hover{border-color:var(--cyan) !important;color:var(--cyan) !important;}
button[kind="primary"], button[kind="primaryFormSubmit"],
button[data-testid="stBaseButton-primary"], button[data-testid="stBaseButton-primaryFormSubmit"]{
  background:linear-gradient(135deg,#3ED09B 0%,#1B9C74 100%) !important;
  color:#07231A !important;border-color:transparent !important;
  border-radius:10px !important;font-weight:800 !important;min-height:40px;
  box-shadow:0 8px 18px rgba(62,208,155,.18) !important;}
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover,
button[data-testid="stBaseButton-primary"]:hover,
button[data-testid="stBaseButton-primaryFormSubmit"]:hover{
  filter:brightness(1.08);color:#07231A !important;}
[data-testid="stAlert"]{border-radius:12px !important;background:#2B2D35 !important;
  border-left:3px solid var(--cyan) !important;}
[data-testid="stAlert"] p{color:#DDE5ED !important;}
[data-testid="stDownloadButton"] > button{border-radius:10px !important;}
.stProgress > div > div > div{background:linear-gradient(90deg,var(--cyan),var(--purple)) !important;}

/* Consent + footer */
.consent-card{background:linear-gradient(120deg,#292B33,#24262D);border:1px solid var(--line);
  border-left:4px solid var(--cyan);border-radius:16px;padding:22px 26px;
  box-shadow:0 10px 28px rgba(0,0,0,.2);margin-bottom:18px;}
.consent-card h2{margin:0 0 8px 0;color:#FFFFFF;}
.app-footer{margin-top:28px;padding-top:14px;border-top:1px solid var(--line);
  display:flex;justify-content:space-between;gap:16px;color:var(--dim);font-size:10.5px;
  letter-spacing:.3px;}
.app-footer strong{color:#C8D2DC;font-weight:700;}
hr{border-color:var(--line);}
[data-testid="stCaptionContainer"] p{color:var(--muted);font-size:11.5px;}
</style>
"""


def apply_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def eyebrow(text: str) -> str:
    return f'<div class="eyebrow">{text}</div>'


def page_header(title: str, subtitle: str, role: str) -> None:
    st.markdown(
        f'<div class="page-header"><div><div class="eyebrow">Hospital Information Governance</div>'
        f'<div class="page-title">{title}</div><div class="page-sub">{subtitle}</div></div>'
        f'<div class="role-badge">{role}</div></div>',
        unsafe_allow_html=True,
    )


def section_label(text: str) -> None:
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:10px;margin:4px 0 12px;">'
        f'<span style="height:2px;width:20px;background:#00CACF;display:inline-block;border-radius:2px;"></span>'
        f'<span class="eyebrow" style="margin:0;">{text}</span></div>',
        unsafe_allow_html=True,
    )


def metric_card(label: str, value, sub: str, tone: str) -> str:
    tones = {"cyan": "tone-cyan", "yellow": "tone-yellow", "purple": "tone-purple", "green": "tone-green"}
    return (
        f'<div class="grad-card {tones.get(tone, "tone-cyan")}">'
        f'<div class="label">{label}</div><div class="value">{value}</div>'
        f'<div class="sub">{sub}</div></div>'
    )


def auth_hero() -> str:
    return (
        '<div class="auth-card">'
        '<div class="auth-mark">S</div>'
        '<div class="eyebrow">Hospital access portal</div>'
        '<div class="auth-title">Welcome back</div>'
        '<div class="auth-sub">Sign in to your role-based workspace, or request an account.</div>'
        '</div>'
    )


def footer(uptime: str, last_sync: str, extra: str = "") -> None:
    right = extra or "SQLite · PBKDF2 · Fernet · append-only audit log"
    st.markdown(
        f'<div class="app-footer"><span>SECURECARE · INFORMATION SECURITY CS-3002</span>'
        f'<span><strong>Uptime</strong> {uptime} &nbsp;·&nbsp; <strong>Last sync</strong> {last_sync}</span>'
        f'<span>{right}</span></div>',
        unsafe_allow_html=True,
    )
