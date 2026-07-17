# Job Applier & Tracker

<img width="1440" height="900" alt="Screenshot 2026-07-18 at 04 59 13" src="https://github.com/user-attachments/assets/fe59fa0a-28ef-415d-8880-875f11df47ed" />

Auto-discovers job postings matching your profile, scores them against your
resume, and tracks them through a Kanban-style pipeline. Applies automatically
for LinkedIn Easy Apply postings; everything else gets pre-filled but held
for your manual review/submit.

## Why not fully auto-submit everywhere?

LinkedIn/Indeed's terms of service prohibit automated interaction, and their
bot detection can flag or ban accounts that submit applications headlessly at
scale. This project automates your own logged-in session at a human-like
pace for **discovery, matching, and tracking** — which is low-risk — and
treats **submission** conservatively:
- LinkedIn Easy Apply: safe-ish to automate (in-platform form, no redirect)
- External ATS (Workday/Greenhouse/Lever): auto-fill, but you click submit

This keeps the project actually usable long-term instead of getting your
account flagged in week one.

## Testing the scraper

**Offline (no LinkedIn account needed):**
```bash
playwright install chromium   # one-time
python -m scraper.tests.test_linkedin_parsing
```
This runs the real parsing code (`LinkedInScraper.parse_results()`) against a
local mock HTML fixture (`scraper/tests/fixtures/mock_linkedin_search.html`)
shaped like LinkedIn's job search results. It verifies the extraction logic
itself — title/company/location/URL/ID parsing, whitespace handling, skipping
linkless cards — but it does **not** prove LinkedIn's live markup still
matches these selectors. LinkedIn changes their DOM periodically; if a live
run comes back with 0 results, this is the first place to check (open the
fixture in a browser next to a real LinkedIn search and diff the class names).

**Live, against your real account (run this on your own machine, not a
sandboxed environment — it needs a real browser window for the one-time login
and network access to linkedin.com):**
```bash
python -c "from scraper.session import first_time_login; first_time_login('https://www.linkedin.com/login')"
# a browser window opens -> log in manually -> press Enter in the terminal

python run_pipeline.py   # subsequent runs reuse the saved session, headless
```
First live run: watch it with `headless=False` in `scraper/session.py`
temporarily, so you can see whether cards are found or whether LinkedIn
served a login wall / CAPTCHA / different layout than expected.

## Setup

```bash
# Dashboard only (what Streamlit Cloud installs)
pip install -r requirements.txt

# Scraper + matcher pipeline (run locally, not on Streamlit Cloud —
# needs a real browser and your authenticated LinkedIn session)
pip install -r requirements-scraper.txt
playwright install chromium

# One-time: create the DB
python -m db.database

# One-time: log into LinkedIn manually so the session is saved
python -c "from scraper.session import first_time_login; first_time_login('https://www.linkedin.com/login')"

# Add your resume text (plain text or markdown) so matching can use it
echo "paste resume text here" > config/resume.txt

# Optional: Gemini API key for the refined match score
export GEMINI_API_KEY=your_key_here
```

## Running it

```bash
# Scrape + match (run manually, or schedule with cron every few hours)
python run_pipeline.py

# Launch the tracker dashboard
streamlit run app/tracker.py
```

## Project structure

```
db/            SQLite schema + data access layer
scraper/       Playwright-based scrapers (per job board) + session handling
matcher/       Resume-vs-JD scoring (rule-based + optional Gemini refinement)
config/        Settings, search filters, resume text
app/           Streamlit tracker dashboard
run_pipeline.py   Orchestrates scrape -> match -> store
```

## Current state / what's next

- [x] DB schema + data layer
- [x] LinkedIn scraper skeleton (selectors will need occasional fixes — LinkedIn's DOM changes)
- [x] Offline parsing test against a mock HTML fixture (`scraper/tests/`)
- [x] Matcher (rule-based working; Gemini call is a stub — port it from Clearance Desk)
- [x] Tracker dashboard
- [ ] Easy Apply automation (fill-and-submit flow for LinkedIn's native apply form)
- [ ] Indeed scraper
- [ ] Scheduled runs (APScheduler or cron wrapper)
- [ ] Duplicate/near-duplicate job detection across sources
