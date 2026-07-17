"""
run_pipeline.py
Entry point: scrape active filters -> score each new job -> store results.
Run manually, schedule with cron / APScheduler at SCRAPE_INTERVAL_HOURS, or
trigger from the Streamlit dashboard (app/tracker.py) via run_scrape_and_match().

First-time setup:
    python -m db.database                 # creates job_tracker.db
    python -c "from scraper.session import first_time_login; first_time_login('https://www.linkedin.com/login')"
    python run_pipeline.py
"""
from scraper.session import BrowserSession
from scraper.linkedin_scraper import LinkedInScraper
from matcher.scorer import score_job
from db import database as db
from config.settings import MATCH_THRESHOLD
from config import resume_loader

SCRAPERS = {
    "linkedin": LinkedInScraper,
    # "indeed": IndeedScraper,  # add once linkedin path is proven out
}

# Kanban stages the user has manually advanced a job into. rescore_all_jobs()
# never touches these — update_match() unconditionally resets status to
# "matched", so rescoring a job you've already marked "applied"/"interview"/
# etc. would silently yank it back to the "Matched" column and wipe that
# progress. Only "discovered"/"matched" jobs (i.e. ones you haven't acted on
# yet) are safe to rescore.
_RESCORE_PROTECTED_STATUSES = {"applied", "interview", "rejected", "offer", "ignored"}


def run_scrape_and_match(headless: bool = True, log=print) -> list[dict]:
    """Scrape all active filters, score newly-found postings, store results.
    Safe to call repeatedly: already-tracked URLs are skipped (DB UNIQUE
    constraint on url), never re-scraped or re-scored here — see
    rescore_all_jobs() for updating existing jobs against a new resume.

    `log` is a callable taking one string arg — defaults to print() for CLI
    use; pass something like a Streamlit placeholder updater to surface
    progress in the UI instead.

    Returns a list of {title, company, score, flag} dicts for jobs processed
    this run (empty list if nothing new was found or no filters are active).
    """
    db.init_db()
    filters = db.get_active_filters()
    if not filters:
        log("No active search filters. Add one via the sidebar or db.database.add_filter(...).")
        return []

    resume_text = resume_loader.load_resume_text()
    if not resume_text:
        log(f"  [warn] No resume found at {resume_loader.RESUME_PATH} — "
            f"Gemini refinement will be skipped, add one via the dashboard or config/resume.txt.")

    processed = []
    with BrowserSession(headless=headless) as context:
        page = context.new_page()

        for f in filters:
            scraper_cls = SCRAPERS.get(f["source"])
            if not scraper_cls:
                log(f"  [skip] No scraper implemented for source '{f['source']}'")
                continue

            log(f"Searching {f['source']} for '{f['keywords']}' in '{f['location']}'...")
            scraper = scraper_cls(page)
            raw_jobs = scraper.search(f["keywords"], f["location"])
            log(f"  found {len(raw_jobs)} postings")

            for job in raw_jobs:
                job_id = db.insert_job(job)
                if job_id is None:
                    continue  # already tracked

                description = job.get("description") or ""
                if not description and hasattr(scraper, "fetch_description"):
                    description = scraper.fetch_description(job["url"])

                result = score_job(description, resume_text=resume_text, use_gemini=bool(resume_text))
                db.update_match(job_id, result["score"], result)

                flag = "MATCH" if result["score"] >= MATCH_THRESHOLD else "low fit"
                log(f"    [{flag}] {job['title']} @ {job['company']} — score {result['score']}")
                processed.append({
                    "title": job["title"], "company": job["company"],
                    "score": result["score"], "flag": flag,
                })

    log("Pipeline run complete.")
    return processed


def rescore_all_jobs(resume_text: str, use_gemini: bool | None = None, log=print) -> int:
    """Re-run matching for every eligible job already in the DB against the
    given resume text — WITHOUT re-scraping. Call this after uploading or
    editing your resume; run_scrape_and_match() alone will never touch
    already-tracked jobs, so old rows would otherwise stay scored against
    whatever resume (or lack of one) was active when they were first found.

    Skips jobs with no stored description (nothing to score against) and
    jobs already moved past "matched" on the kanban board (see
    _RESCORE_PROTECTED_STATUSES above), so it can't silently undo manual
    status changes.

    Returns how many jobs were actually rescored.
    """
    if not resume_text or not resume_text.strip():
        log("No resume text provided — nothing to rescore against.")
        return 0

    jobs = db.get_jobs()  # all jobs, any status/score
    count = 0
    skipped_protected = 0
    for job in jobs:
        if job["status"] in _RESCORE_PROTECTED_STATUSES:
            skipped_protected += 1
            continue

        description = (job.get("description") or "").strip()
        if not description:
            continue  # nothing to score against; leave as-is

        result = score_job(
            description, resume_text=resume_text,
            use_gemini=bool(resume_text) if use_gemini is None else use_gemini,
        )
        db.update_match(job["id"], result["score"], result)
        count += 1

    if skipped_protected:
        log(f"Rescored {count} job(s); left {skipped_protected} untouched "
            f"(already moved past 'matched' on your board).")
    else:
        log(f"Rescored {count} job(s) against the current resume.")
    return count


if __name__ == "__main__":
    run_scrape_and_match(headless=False)