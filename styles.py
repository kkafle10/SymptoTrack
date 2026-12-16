"""
styles.py - CSS theme and small page layout helpers.
"""

import streamlit as st

TEAL = "#0F766E"
CSS = """
<style>
/* Page width and spacing */
.block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1200px;}

/* Header banner at the top of every page */
.st-hero {
  background: linear-gradient(120deg, #0F766E 0%, #14B8A6 60%, #5EEAD4 100%);
  border-radius: 16px; padding: 28px 32px; margin-bottom: 1.4rem; color: white;
  box-shadow: 0 8px 24px rgba(15, 118, 110, 0.18);
}
.st-hero h1 {color: white; font-size: 2rem; margin: 0 0 4px 0; padding: 0;}
.st-hero p {color: rgba(255,255,255,0.92); font-size: 1.02rem; margin: 0;}
.st-hero .tag {display: inline-block; background: rgba(255,255,255,0.18);
  border-radius: 999px; padding: 2px 12px; font-size: 0.78rem; margin-bottom: 10px;
  letter-spacing: 0.04em; text-transform: uppercase;}

/* Section titles */
.st-section {font-size: 1.15rem; font-weight: 650; color: #0F172A;
  margin: 1.6rem 0 0.2rem 0; display: flex; align-items: center; gap: 8px;}
.st-section .req {font-size: 0.7rem; font-weight: 600; color: #0F766E;
  background: #CCFBF1; border-radius: 6px; padding: 1px 7px;}
.st-sub {color: #64748B; font-size: 0.88rem; margin-bottom: 0.6rem;}

/* Metric cards */
div[data-testid="stMetric"] {
  background: white; border: 1px solid #E2E8F0; border-radius: 14px;
  padding: 16px 18px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
}
div[data-testid="stMetricLabel"] p {color: #64748B; font-size: 0.85rem;}

/* Bordered containers look like cards */
div[data-testid="stVerticalBlockBorderWrapper"] {background: white;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);}

/* Feature cards on the home page */
.feature {background: white; border: 1px solid #E2E8F0; border-radius: 14px;
  padding: 18px; height: 100%; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);}
.feature .icon {font-size: 1.6rem;}
.feature h4 {margin: 6px 0 4px 0; font-size: 1rem; color: #0F172A;}
.feature p {margin: 0; color: #64748B; font-size: 0.88rem;}

/* Step list on the home page */
.step {display: flex; gap: 12px; align-items: flex-start; margin-bottom: 10px;}
.step .num {background: #0F766E; color: white; border-radius: 999px; min-width: 28px;
  height: 28px; display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 0.85rem;}
.step div p {margin: 0;}

/* Sidebar */
section[data-testid="stSidebar"] {border-right: 1px solid #E2E8F0;}
.brand {font-size: 1.35rem; font-weight: 750; color: #0F766E; margin-bottom: 0;}
.brand-sub {color: #64748B; font-size: 0.82rem; margin-top: 0;}

/* Disclaimer footer */
.disclaimer {background: #FFF7ED; border: 1px solid #FED7AA; color: #9A3412;
  border-radius: 12px; padding: 12px 16px; font-size: 0.85rem; margin-top: 2rem;}

/* ================= ANIMATIONS ================= */
@keyframes fadeUp   {from {opacity: 0; transform: translateY(14px);} to {opacity: 1; transform: none;}}
@keyframes fadeIn   {from {opacity: 0;} to {opacity: 1;}}
@keyframes slideIn  {from {opacity: 0; transform: translateX(-16px);} to {opacity: 1; transform: none;}}
@keyframes gradShift{0% {background-position: 0% 50%;} 50% {background-position: 100% 50%;} 100% {background-position: 0% 50%;}}
@keyframes floaty   {0%,100% {transform: translateY(0) scale(1);} 50% {transform: translateY(-12px) scale(1.06);}}
@keyframes drawLine {from {stroke-dashoffset: 260;} to {stroke-dashoffset: 0;}}
@keyframes beat     {0%,100% {transform: scale(1);} 12% {transform: scale(1.25);} 24% {transform: scale(1);} 36% {transform: scale(1.15);} 48% {transform: scale(1);}}
@keyframes shimmer  {0% {transform: translateX(-120%);} 100% {transform: translateX(220%);}}
@keyframes popIn    {from {opacity: 0; transform: scale(0.9);} to {opacity: 1; transform: none;}}

/* Every block on a page fades up in sequence */
div[data-testid="stMainBlockContainer"] [data-testid="stElementContainer"] {animation: fadeUp 0.55s cubic-bezier(.2,.7,.2,1) both;}
div[data-testid="stMainBlockContainer"] [data-testid="stElementContainer"]:nth-child(2) {animation-delay: 0.06s;}
div[data-testid="stMainBlockContainer"] [data-testid="stElementContainer"]:nth-child(3) {animation-delay: 0.12s;}
div[data-testid="stMainBlockContainer"] [data-testid="stElementContainer"]:nth-child(4) {animation-delay: 0.18s;}
div[data-testid="stMainBlockContainer"] [data-testid="stElementContainer"]:nth-child(5) {animation-delay: 0.24s;}
div[data-testid="stMainBlockContainer"] [data-testid="stElementContainer"]:nth-child(n+6) {animation-delay: 0.30s;}

/* Header banner: moving gradient + floating bubbles + shine */
.st-hero {background: linear-gradient(120deg, #0B5E57, #0F766E, #14B8A6, #2DD4BF, #0F766E);
  background-size: 300% 300%; animation: gradShift 12s ease infinite; position: relative; overflow: hidden;}
.st-hero::before {content: ""; position: absolute; right: -40px; top: -60px; width: 220px; height: 220px;
  border-radius: 50%; background: rgba(255,255,255,0.12); animation: floaty 7s ease-in-out infinite;}
.st-hero::after {content: ""; position: absolute; right: 150px; bottom: -70px; width: 140px; height: 140px;
  border-radius: 50%; background: rgba(255,255,255,0.09); animation: floaty 9s ease-in-out infinite reverse;}
.st-hero h1, .st-hero p, .st-hero .tag {position: relative; z-index: 1;}
.st-hero .shine {position: absolute; top: 0; left: 0; width: 40%; height: 100%; z-index: 0;
  background: linear-gradient(100deg, transparent, rgba(255,255,255,0.16), transparent);
  animation: shimmer 5.5s ease-in-out infinite;}

/* Hover lift on cards */
div[data-testid="stMetric"], .feature, div[data-testid="stVerticalBlockBorderWrapper"] {
  transition: transform .25s ease, box-shadow .25s ease, border-color .25s ease;}
div[data-testid="stMetric"]:hover, .feature:hover {transform: translateY(-4px);
  box-shadow: 0 12px 28px rgba(15,118,110,0.16); border-color: #5EEAD4;}
.feature .icon {display: inline-block; transition: transform .3s ease;}
.feature:hover .icon {transform: scale(1.25) rotate(-6deg);}
.step {transition: transform .2s ease;} .step:hover {transform: translateX(6px);}
.step .num {transition: transform .2s ease;} .step:hover .num {transform: scale(1.15);}
.st-section .req {animation: popIn .5s ease both;}

/* Buttons */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
  transition: transform .15s ease, box-shadow .2s ease;}
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {
  transform: translateY(-2px); box-shadow: 0 6px 16px rgba(15,118,110,0.28);}

/* Disclaimer */
.disclaimer {animation: fadeIn 1s ease .4s both;}

/* ================= SIDEBAR ================= */
section[data-testid="stSidebar"] {
  background: linear-gradient(175deg, #062E2B 0%, #0B4F4A 55%, #0F766E 100%) !important;
  border-right: none;}
section[data-testid="stSidebar"] * {color: #E6FFFA;}
section[data-testid="stSidebar"] hr {border-color: rgba(255,255,255,0.14);}

.logo-row {display: flex; align-items: center; gap: 10px; animation: slideIn .6s ease both;}
.logo-badge {width: 42px; height: 42px; border-radius: 12px; display: flex; align-items: center;
  justify-content: center; font-size: 1.3rem; background: rgba(255,255,255,0.14);
  box-shadow: inset 0 0 0 1px rgba(255,255,255,0.2); animation: beat 2.4s ease-in-out infinite;}
.logo-name {font-size: 1.3rem; font-weight: 800; color: white !important; line-height: 1.1;}
.logo-sub {font-size: 0.72rem; color: #99F6E4 !important; letter-spacing: .03em;}
.ecg {display: block; margin: 12px 0 4px 0; opacity: .9;}
.ecg path {stroke: #5EEAD4; stroke-width: 2; fill: none; stroke-linecap: round; stroke-linejoin: round;
  stroke-dasharray: 260; animation: drawLine 3s linear infinite;}

.side-label {font-size: 0.68rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase;
  color: #5EEAD4 !important; margin: 14px 0 4px 4px;}

/* Navigation: radio buttons restyled as pills (Streamlit wraps each option in a div) */
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] {gap: 4px; width: 100%;}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div {width: 100%;}
section[data-testid="stSidebar"] [data-testid="stRadioOption"] {
  background: transparent; border-radius: 12px; padding: 9px 12px; width: 100%; box-sizing: border-box; display: flex;
  transition: background .2s ease, transform .2s ease, box-shadow .2s ease; cursor: pointer;}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div {animation: slideIn .5s ease both;}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(1) {animation-delay: .05s;}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(2) {animation-delay: .10s;}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(3) {animation-delay: .15s;}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(4) {animation-delay: .20s;}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(5) {animation-delay: .25s;}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(6) {animation-delay: .30s;}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover {background: rgba(255,255,255,0.10); transform: translateX(4px);}
/* hide the round radio dot (first child of the label's content) */
section[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child {display: none !important;}
section[data-testid="stSidebar"] [data-testid="stRadioOption"] p {font-size: 0.95rem; font-weight: 500; margin: 0;}
section[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] {
  background: linear-gradient(90deg, rgba(94,234,212,0.30), rgba(94,234,212,0.05));
  box-shadow: inset 3px 0 0 #5EEAD4;}
section[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p {font-weight: 700; color: white !important;}

/* Live stats card in the sidebar */
.side-card {background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.14);
  border-radius: 14px; padding: 12px 14px; margin-top: 6px; animation: popIn .6s ease .3s both;}
.side-card .row {display: flex; justify-content: space-between; align-items: baseline; padding: 3px 0;}
.side-card .k {font-size: 0.78rem; color: #99F6E4 !important;}
.side-card .v {font-size: 1.1rem; font-weight: 750; color: white !important;}
.side-note {font-size: 0.72rem; color: #99F6E4 !important; margin-top: 14px; line-height: 1.4; opacity: .85;}

/* Sidebar expander */
section[data-testid="stSidebar"] details {background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.12) !important; border-radius: 12px;}
section[data-testid="stSidebar"] details summary:hover {background: rgba(255,255,255,0.06);}
section[data-testid="stSidebar"] button {color: #062E2B !important;}

/* Accessibility: turn motion off if the user's system asks for it */
@media (prefers-reduced-motion: reduce) {* {animation: none !important; transition: none !important;}}
</style>
"""


# Injects the CSS into the page.
def apply():
    """Inject the CSS. Called once at the top of app.py."""
    st.markdown(CSS, unsafe_allow_html=True)


# Draws the banner at the top of a page.
def page_header(title, subtitle, tag=None):
    tag_html = f'<span class="tag">{tag}</span><br>' if tag else ""
    st.markdown(f'<div class="st-hero"><div class="shine"></div>{tag_html}<h1>{title}</h1><p>{subtitle}</p></div>',
                unsafe_allow_html=True)


# Draws a section heading with an optional subtitle.
def section(title, req=None, subtitle=None):
    """Section heading with an optional subtitle."""
    badge = ""
    st.markdown(f'<div class="st-section">{title} {badge}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="st-sub">{subtitle}</div>', unsafe_allow_html=True)


# Draws one feature card on the home page.
def feature_card(icon, title, text):
    st.markdown(f'<div class="feature"><div class="icon">{icon}</div><h4>{title}</h4><p>{text}</p></div>',
                unsafe_allow_html=True)


# Draws one numbered step on the home page.
def step(num, html):
    st.markdown(f'<div class="step"><span class="num">{num}</span><div><p>{html}</p></div></div>',
                unsafe_allow_html=True)


# Draws the disclaimer box at the bottom of every page.
def disclaimer(text):
    st.markdown(f'<div class="disclaimer">⚠️ <b>Not medical advice.</b> {text}</div>',
                unsafe_allow_html=True)


# Draws the logo at the top of the sidebar.
def sidebar_brand():
    """Sidebar logo."""
    st.markdown(
        '<div class="logo-row"><div class="logo-badge">🩺</div>'
        '<div><div class="logo-name">SymptoTrack</div>'
        '<div class="logo-sub">Insights &amp; Health Summaries</div></div></div>'
        '<svg class="ecg" width="100%" height="34" viewBox="0 0 220 34" preserveAspectRatio="none">'
        '<path d="M0 18 H55 L66 18 L74 4 L86 31 L95 12 L102 18 H220"/></svg>'
        '<div class="side-label">Menu</div>', unsafe_allow_html=True)


# Draws the small live-stats card in the sidebar.
def sidebar_stats(n_entries, n_symptoms, avg_severity):
    """Small live-stats card under the menu."""
    avg = f"{avg_severity:.1f}" if avg_severity == avg_severity else "–"
    st.markdown(
        '<div class="side-label">Your data</div><div class="side-card">'
        f'<div class="row"><span class="k">Entries</span><span class="v">{n_entries}</span></div>'
        f'<div class="row"><span class="k">Symptoms</span><span class="v">{n_symptoms}</span></div>'
        f'<div class="row"><span class="k">Avg severity</span><span class="v">{avg}</span></div></div>'
        '<div class="side-note">For tracking and communication only. Not a diagnostic tool.</div>',
        unsafe_allow_html=True)
