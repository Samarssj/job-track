"""
app/tracker.py
Kanban-style dashboard for reviewing scraped/matched jobs and moving them
through the pipeline. Run with: streamlit run app/tracker.py
"""
import streamlit as st
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from db import database as db
from config.settings import MATCH_THRESHOLD
from config import resume_loader
from run_pipeline import run_scrape_and_match, rescore_all_jobs

st.set_page_config(page_title="Job Application Tracker", layout="wide")
db.init_db()

st.title("📋 Job Application Tracker")

# --- Sidebar: resume + filters ---
with st.sidebar:
    st.header("Resume")
    if resume_loader.has_resume():
        st.success("Resume loaded — used for job matching.")
    else:
        st.warning("No resume yet — job matching won't run until one is added.")

    uploaded = st.file_uploader("Upload resume", type=["pdf", "txt"], label_visibility="collapsed")
    if uploaded is not None:
        try:
            if uploaded.type == "application/pdf" or uploaded.name.lower().endswith(".pdf"):
                text = resume_loader.extract_text_from_pdf(uploaded.getvalue())
            else:
                text = uploaded.getvalue().decode("utf-8")
            resume_loader.save_resume_text(text)
            st.success(f"Resume saved from {uploaded.name} ({len(text)} characters).")
            st.caption("⬇️ Click **Rescore existing jobs** below to apply this to jobs already on your board.")
        except ValueError as e:
            st.error(str(e))
        except UnicodeDecodeError:
            st.error("Couldn't read that .txt file — make sure it's UTF-8 encoded, or upload a PDF instead.")

    with st.expander("Or paste resume text"):
        pasted = st.text_area("Resume text", value=resume_loader.load_resume_text(), height=150,
                               label_visibility="collapsed")
        if st.button("Save pasted text"):
            resume_loader.save_resume_text(pasted)
            st.success("Resume text saved.")
            st.rerun()

    if st.button("🔁 Rescore existing jobs", use_container_width=True,
                  help="Re-run matching for jobs already on your board against the "
                       "resume above, without scraping for new postings. Jobs you've "
                       "already moved to Applied/Interview/etc. are left untouched."):
        resume_text = resume_loader.load_resume_text()
        if not resume_text.strip():
            st.error("No resume text saved yet — add one above first.")
        else:
            with st.spinner("Rescoring existing jobs..."):
                count = rescore_all_jobs(resume_text, log=lambda *_: None)
            st.success(f"Rescored {count} job(s).")
            st.rerun()

    st.divider()
    st.header("Pipeline")
    st.caption(
        "Scrapes your active search filters below and scores anything new. "
        "Reuses your saved LinkedIn login — no separate terminal step needed."
    )
    show_browser = st.checkbox(
        "Show browser window while scraping", value=False,
        help="Leave this off for normal use. Turn it on if a run keeps failing and "
             "you want to watch what LinkedIn is actually showing.",
    )
    if st.button("▶️ Scrape new jobs now", use_container_width=True, type="primary"):
        log_lines = []
        log_box = st.empty()

        def ui_log(msg: str):
            log_lines.append(msg)
            log_box.code("\n".join(log_lines))

        try:
            with st.spinner("Scraping — this can take a minute or two per filter..."):
                results = run_scrape_and_match(headless=not show_browser, log=ui_log)
            if results:
                st.success(f"Done — processed {len(results)} new posting(s).")
            else:
                st.info("Done — no new postings found (or none matched your active filters).")
            st.rerun()
        except Exception as e:
            st.error(
                f"Scrape failed: {e}\n\n"
                "If this mentions the browser profile being locked, make sure no other "
                "run_pipeline.py process (terminal or another browser tab of this app) "
                "is currently using it."
            )

    st.divider()
    st.header("Filters")
    min_score = st.slider("Minimum match score", 0, 100, MATCH_THRESHOLD)
    status_filter = st.selectbox(
        "Status", ["all", "discovered", "matched", "applied", "interview", "rejected", "offer", "ignored"]
    )

    st.divider()
    st.header("Add search filter")
    with st.form("add_filter"):
        name = st.text_input("Filter name")
        keywords = st.text_input("Keywords", placeholder="AI Engineer OR ML Engineer")
        location = st.text_input("Location", placeholder="India")
        source = st.selectbox("Source", ["linkedin", "indeed"])
        if st.form_submit_button("Add") and name and keywords:
            db.add_filter(name, keywords, location, source)
            st.success(f"Added filter: {name}")

# --- Main board ---
status = None if status_filter == "all" else status_filter
jobs = db.get_jobs(status=status, min_score=min_score if min_score > 0 else None)

st.caption(f"{len(jobs)} job(s) matching current filters")

STAGES = ["discovered", "matched", "applied", "interview", "rejected", "offer"]
cols = st.columns(len(STAGES))

for col, stage in zip(cols, STAGES):
    with col:
        st.subheader(stage.title())
        stage_jobs = [j for j in jobs if j["status"] == stage]
        for job in stage_jobs:
            with st.container(border=True):
                st.markdown(f"**{job['title']}**")
                st.caption(f"{job['company']} · {job['location'] or '—'}")
                if job["match_score"] is not None:
                    st.progress(min(job["match_score"] / 100, 1.0), text=f"{job['match_score']}% match")
                st.markdown(f"[View posting]({job['url']})")

                new_status = st.selectbox(
                    "Move to", STAGES + ["ignored"],
                    index=STAGES.index(stage) if stage in STAGES else 0,
                    key=f"status_{job['id']}",
                    label_visibility="collapsed",
                )
                if new_status != job["status"]:
                    db.update_status(job["id"], new_status)
                    st.rerun()

st.divider()
st.caption(
    "Use the ▶️ Scrape button in the sidebar to pull in new postings, or schedule "
    "run_pipeline.py separately (cron / APScheduler) if you'd rather it run unattended."
)