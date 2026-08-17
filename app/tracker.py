"""JobTrack recruiting command center — Streamlit dashboard."""
import sys
from pathlib import Path

import streamlit as st

sys.path.append(str(Path(__file__).parent.parent))
from config import resume_loader
from config.settings import MATCH_THRESHOLD
from db import database as db
from run_pipeline import rescore_all_jobs, run_scrape_and_match

st.set_page_config(
    page_title="JobTrack · Recruiting Command Center",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)
db.init_db()

STAGES = ["discovered", "matched", "applied", "interview", "rejected", "offer"]
STAGE_META = {
    "discovered": ("Discovered", "Fresh opportunities", "#7c8da6", "01"),
    "matched": ("Shortlist", "Strong resume fit", "#2f80ed", "02"),
    "applied": ("Applied", "Applications sent", "#8b5cf6", "03"),
    "interview": ("Interview", "Conversations started", "#f59e0b", "04"),
    "rejected": ("Closed", "Not moving forward", "#e06c75", "05"),
    "offer": ("Offers", "Wins in progress", "#1a9c74", "06"),
}

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
:root { --ink:#332b24; --muted:#85786a; --line:#d8cabb; --paper:#eee5d9; --green:#16845f; --green-dark:#0d6046; --mint:#1a9c74; --lime:#8fbf3d; --brown:#765b45; --espresso:#3b3028; }
.stApp { background: radial-gradient(circle at 86% 3%, rgba(26,156,116,.13), transparent 26rem), radial-gradient(circle at 9% 26%, rgba(139,107,76,.16), transparent 24rem), #e8ded2; color:var(--ink); font-family:'Manrope', sans-serif; }
.stApp:before { content:''; position:fixed; inset:0; pointer-events:none; opacity:.28; z-index:0; background-image:linear-gradient(rgba(92,69,49,.055) 1px, transparent 1px),linear-gradient(90deg,rgba(92,69,49,.055) 1px,transparent 1px); background-size:34px 34px; mask-image:linear-gradient(to bottom, black, transparent 78%); }
section[data-testid="stSidebar"] { background:rgba(224,211,196,.94); border-right:1px solid var(--line); } header[data-testid="stHeader"] { background:rgba(232,222,210,.98); } [data-testid="stDecoration"] { background:transparent; } div[data-testid="stToolbar"] { background:transparent; }
section[data-testid="stSidebar"] > div { padding-top:2rem; } section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] small, section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color:#5b4a3b !important; } section[data-testid="stSidebar"] [data-testid="stAlert"] p, section[data-testid="stSidebar"] [data-testid="stAlert"] span { color:#4a382b !important; } section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { color:#5b4a3b !important; }
.block-container { max-width:1540px; padding:2.2rem 3.5rem 3rem; position:relative; z-index:1; }
.hero { display:flex; justify-content:space-between; align-items:flex-end; gap:2rem; padding:1.4rem 0 1.8rem; }
.kicker { color:var(--green); font-family:'DM Mono',monospace; font-size:.70rem; letter-spacing:.15em; text-transform:uppercase; font-weight:500; margin-bottom:.75rem; }
.hero h1 { color:var(--espresso); font-size:clamp(2rem,3vw,3.25rem); letter-spacing:-.055em; line-height:1.04; margin:0; font-weight:800; }
.hero p { color:var(--muted); font-size:1rem; margin:.8rem 0 0; max-width:620px; }
.hero-mark { background:var(--ink); color:#fff; border-radius:18px; width:82px; height:82px; display:flex; align-items:center; justify-content:center; box-shadow:0 14px 30px rgba(23,32,51,.18); } .hero-mark svg { width:45px; height:45px; stroke:#f7f1e8; stroke-width:1.8; fill:none; stroke-linecap:round; stroke-linejoin:round; }
.metrics { display:grid; grid-template-columns:repeat(4,1fr); gap:.8rem; margin:.5rem 0 1.8rem; }
.metric { background:rgba(244,235,224,.88); border:1px solid var(--line); border-radius:16px; padding:1.05rem 1.15rem; box-shadow:0 6px 20px rgba(22,39,69,.04); }
.metric-label { color:var(--muted); font-size:.72rem; text-transform:uppercase; letter-spacing:.10em; font-weight:700; }
.metric-value { color:var(--ink); font-size:1.75rem; font-weight:800; letter-spacing:-.04em; margin-top:.28rem; }
.metric-note { color:#85786a; font-size:.75rem; margin-top:.18rem; }
.section-bar { display:flex; justify-content:space-between; align-items:center; margin:1.2rem 0 .75rem; }
.section-title { color:var(--ink); font-size:1.05rem; font-weight:800; letter-spacing:-.02em; }
.section-note { color:var(--muted); font-size:.8rem; }
.board { display:grid; grid-template-columns:repeat(6,minmax(185px,1fr)); gap:.7rem; align-items:start; }
.column { background:rgba(222,209,194,.70); border:1px solid var(--line); border-radius:17px; padding:.7rem; min-height:230px; }
.column-head { border-top:3px solid var(--accent); padding:.3rem .25rem .7rem; margin-bottom:.3rem; }
.column-number { color:var(--accent); font-family:'DM Mono',monospace; font-size:.68rem; }
.column-title { color:var(--ink); font-size:.88rem; font-weight:800; margin-top:.25rem; }
.column-count { color:var(--muted); font-size:.7rem; margin-top:.12rem; }
.job-card { background:#f2e9de; border:1px solid #d7c6b4; border-radius:13px; padding:.78rem; margin:.55rem 0; box-shadow:0 5px 14px rgba(22,39,69,.045); }
.job-card:hover { border-color:#a7d8bd; transform:translateY(-1px); }
.company-line { display:flex; gap:.55rem; align-items:center; margin-bottom:.62rem; }
.company-badge { background:#dcebdc; color:var(--green-dark); width:29px; height:29px; border-radius:9px; display:flex; align-items:center; justify-content:center; font-size:.72rem; font-weight:800; }
.job-title { color:var(--espresso); font-size:.83rem; line-height:1.25; font-weight:800; margin-bottom:.18rem; }
.company-name { color:var(--muted); font-size:.69rem; }
.job-meta { color:#796d61; font-size:.68rem; margin:.25rem 0 .5rem; }
.score-pill { display:inline-block; background:#e2f4e9; color:#11734f; border-radius:999px; padding:.18rem .45rem; font-family:'DM Mono',monospace; font-size:.67rem; font-weight:500; }
.stProgress > div > div > div > div { background-color:var(--mint); }
.empty-board { background:rgba(239,228,215,.78); border:1px dashed #b9a894; border-radius:18px; padding:3rem; text-align:center; color:var(--muted); }
.empty-board strong { color:var(--espresso); display:block; font-size:1.15rem; margin-bottom:.35rem; }
.sidebar-brand { padding:0 .3rem 1.3rem; border-bottom:1px solid var(--line); margin-bottom:1.2rem; }
.sidebar-brand strong { display:block; color:var(--espresso); font-size:1.2rem; letter-spacing:-.04em; }
.sidebar-brand span { color:var(--green); font-family:'DM Mono',monospace; font-size:.65rem; letter-spacing:.12em; text-transform:uppercase; }
.sidebar-label { color:var(--muted); font-family:'DM Mono',monospace; font-size:.66rem; letter-spacing:.12em; text-transform:uppercase; margin:1.2rem 0 .55rem; }
div[data-testid="stButton"] > button { border-radius:10px; font-weight:700; } div[data-testid="stButton"] > button:not([kind="primary"]) { color:#4a382b; border-color:#b9a894; background:#eee2d4; } div[data-testid="stButton"] > button[kind="primary"] { background:linear-gradient(135deg,#0d6046,#1a9c74); border-color:#0d6046; } input[type="range"] { accent-color:var(--green); }
@media (max-width: 1100px) { .board { grid-template-columns:repeat(3,1fr); } .metrics { grid-template-columns:repeat(2,1fr); } }
</style>
""",
    unsafe_allow_html=True,
)

# Sidebar: controls stay functional, but are visually grouped as a recruiter workspace.
with st.sidebar:
    st.markdown('<div class="sidebar-brand"><strong>JobTrack</strong><span>recruiting command center</span></div>', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-label">Candidate profile</div>', unsafe_allow_html=True)
    if resume_loader.has_resume():
        st.success("Resume ready for matching")
    else:
        st.warning("Add a resume to activate matching")

    uploaded = st.file_uploader("Upload resume", type=["pdf", "txt"], label_visibility="collapsed")
    if uploaded is not None:
        try:
            if uploaded.type == "application/pdf" or uploaded.name.lower().endswith(".pdf"):
                text = resume_loader.extract_text_from_pdf(uploaded.getvalue())
            else:
                text = uploaded.getvalue().decode("utf-8")
            resume_loader.save_resume_text(text)
            st.success(f"Saved {uploaded.name} · {len(text):,} chars")
        except ValueError as e:
            st.error(str(e))
        except UnicodeDecodeError:
            st.error("Please upload a UTF-8 text file or PDF.")

    with st.expander("Paste resume text"):
        pasted = st.text_area("Resume text", value=resume_loader.load_resume_text(), height=150, label_visibility="collapsed")
        if st.button("Save profile", use_container_width=True):
            resume_loader.save_resume_text(pasted)
            st.success("Profile saved")
            st.rerun()

    if st.button("Rescore existing jobs", use_container_width=True, help="Re-run matching without scraping new jobs."):
        resume_text = resume_loader.load_resume_text()
        if not resume_text.strip():
            st.error("Add a resume first.")
        else:
            with st.spinner("Refreshing fit scores..."):
                count = rescore_all_jobs(resume_text, log=lambda *_: None)
            st.success(f"Updated {count} job(s)")
            st.rerun()

    st.markdown('<div class="sidebar-label">Discovery pipeline</div>', unsafe_allow_html=True)
    st.caption("Pull new roles from active filters and score them against your profile.")
    show_browser = st.checkbox("Show browser while scraping", value=False)
    if st.button("Run discovery pipeline", use_container_width=True, type="primary"):
        log_lines = []
        log_box = st.empty()

        def ui_log(msg: str):
            log_lines.append(msg)
            log_box.code("\n".join(log_lines))

        try:
            with st.spinner("Searching for relevant roles..."):
                results = run_scrape_and_match(headless=not show_browser, log=ui_log)
            st.success(f"Processed {len(results)} new role(s)" if results else "No new roles found")
            st.rerun()
        except Exception as e:
            st.error(f"Discovery failed: {e}")

    st.markdown('<div class="sidebar-label">Board filters</div>', unsafe_allow_html=True)
    min_score = st.slider("Minimum fit score", 0, 100, MATCH_THRESHOLD)
    status_filter = st.selectbox("Status", ["all", *STAGES, "ignored"], format_func=lambda x: "All statuses" if x == "all" else x.title())

    st.markdown('<div class="sidebar-label">Search profile</div>', unsafe_allow_html=True)
    with st.form("add_filter"):
        name = st.text_input("Filter name", placeholder="Senior ML roles")
        keywords = st.text_input("Keywords", placeholder="AI Engineer OR ML Engineer")
        location = st.text_input("Location", placeholder="Remote · India")
        source = st.selectbox("Source", ["linkedin", "indeed"])
        if st.form_submit_button("Add search lane", use_container_width=True) and name and keywords:
            db.add_filter(name, keywords, location, source)
            st.success(f"Added {name}")

status = None if status_filter == "all" else status_filter
jobs = db.get_jobs(status=status, min_score=min_score if min_score > 0 else None)
all_jobs = db.get_jobs()

# Header and summary metrics.
st.markdown(
    '<div class="hero"><div><div class="kicker">Personal job search · 2026</div><h1>Your next opportunity,<br>organized.</h1><p>Turn scattered job hunting into a clear pipeline. Find roles with signal, prioritize your strongest matches, and keep momentum visible.</p></div><div class="hero-mark" style="background:linear-gradient(145deg,#0d6046,#1a9c74)" aria-label="Search jobs"><svg viewBox="0 0 28 28" role="img" aria-label="Briefcase with search"><rect x="3" y="8" width="17" height="13" rx="2"></rect><path d="M8 8V6.5A1.5 1.5 0 0 1 9.5 5h4A1.5 1.5 0 0 1 15 6.5V8"></path><path d="M3 12h17"></path><circle cx="19" cy="19" r="4"></circle><path d="m22 22 3 3"></path></svg></div></div>',
    unsafe_allow_html=True,
)

matched = [j for j in all_jobs if j.get("match_score") is not None and j["match_score"] >= MATCH_THRESHOLD]
active = [j for j in all_jobs if j.get("status") in {"matched", "applied", "interview", "offer"}]
interviews = [j for j in all_jobs if j.get("status") == "interview"]
avg_score = round(sum(j["match_score"] for j in matched) / len(matched)) if matched else 0

st.markdown(
    f'''<div class="metrics">
    <div class="metric"><div class="metric-label">Roles in workspace</div><div class="metric-value">{len(all_jobs)}</div><div class="metric-note">Across your tracked sources</div></div>
    <div class="metric"><div class="metric-label">Strong matches</div><div class="metric-value">{len(matched)}</div><div class="metric-note">Above your {MATCH_THRESHOLD}% threshold</div></div>
    <div class="metric"><div class="metric-label">Active pipeline</div><div class="metric-value">{len(active)}</div><div class="metric-note">Matched through offer</div></div>
    <div class="metric"><div class="metric-label">Avg. fit score</div><div class="metric-value">{avg_score}%</div><div class="metric-note">{len(interviews)} interview conversation(s)</div></div>
    </div>''',
    unsafe_allow_html=True,
)

st.markdown('<div class="section-bar"><div class="section-title">Opportunity pipeline</div><div class="section-note">Showing roles that match your current view · sorted by fit</div></div>', unsafe_allow_html=True)

if not jobs:
    st.markdown('<div class="empty-board"><strong>Your pipeline is ready for its first role.</strong>Add a search lane in the sidebar, upload your resume, then run the discovery pipeline to bring relevant opportunities here.</div>', unsafe_allow_html=True)
else:
    board_html = '<div class="board">'
    for stage in STAGES:
        label, subtitle, accent, number = STAGE_META[stage]
        count = len([j for j in jobs if j.get("status") == stage])
        board_html += f'<div class="column" style="--accent:{accent}"><div class="column-head"><div class="column-number">{number}</div><div class="column-title">{label}</div><div class="column-count">{count} role(s) · {subtitle}</div></div>'
        for job in [j for j in jobs if j.get("status") == stage]:
            title = str(job.get("title") or "Untitled role")
            company = str(job.get("company") or "Unknown company")
            location = str(job.get("location") or "Location not listed")
            initials = "".join(word[0] for word in company.split()[:2]).upper() or "JR"
            score = job.get("match_score")
            score_markup = f'<span class="score-pill">{round(score)}% fit</span>' if score is not None else '<span class="score-pill">Unscored</span>'
            board_html += f'<div class="job-card"><div class="company-line"><div class="company-badge">{initials}</div><div><div class="job-title">{title}</div><div class="company-name">{company}</div></div></div><div class="job-meta">⌖ {location}</div>{score_markup}</div>'
        board_html += '</div>'
    board_html += '</div>'
    st.markdown(board_html, unsafe_allow_html=True)

    st.markdown('<div class="section-bar"><div class="section-title">Update a role</div><div class="section-note">Use the controls below to move opportunities forward</div></div>', unsafe_allow_html=True)
    selected = st.selectbox("Choose a role", jobs, format_func=lambda j: f"{j.get('title', 'Untitled')} · {j.get('company', 'Unknown')}", key="selected_job")
    current_stage = selected.get("status") or "discovered"
    new_status = st.selectbox("Move to stage", STAGES + ["ignored"], index=(STAGES + ["ignored"]).index(current_stage) if current_stage in STAGES + ["ignored"] else 0, key=f"move_{selected['id']}")
    if new_status != current_stage and st.button("Save pipeline update", type="primary"):
        db.update_status(selected["id"], new_status)
        st.success(f"Moved {selected.get('title', 'role')} to {new_status.title()}")
        st.rerun()

st.markdown('<div style="height:1.5rem"></div><div style="color:#8a96a8;font-size:.75rem;text-align:center">JobTrack · discovery with signal, decisions with intention</div>', unsafe_allow_html=True)
