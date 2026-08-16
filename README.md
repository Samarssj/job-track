<div align="center">

# JobTrack

### A privacy-conscious job discovery, matching, and application pipeline

<p>
  <a href="https://github.com/Samarssj/job-track"><img src="https://img.shields.io/github/stars/Samarssj/job-track?style=flat-square&color=F4B942" alt="GitHub stars"></a>
  <a href="https://github.com/Samarssj/job-track/network/members"><img src="https://img.shields.io/github/forks/Samarssj/job-track?style=flat-square" alt="GitHub forks"></a>
  <a href="https://github.com/Samarssj/job-track"><img src="https://img.shields.io/badge/status-active-success?style=flat-square" alt="Project status"></a>
</p>

<p><strong>Discover relevant roles. Score them against your resume. Move every opportunity forward.</strong></p>

<p><img src="https://github.com/user-attachments/assets/fe59fa0a-28ef-415d-8880-875f11df47ed" alt="JobTrack dashboard preview" width="900"></p>

</div>

## What is JobTrack?

JobTrack is a personal job-search workspace that brings discovery, resume-aware matching, and application tracking into one focused workflow. It collects postings from supported job boards, evaluates their fit against your resume, and presents the results in a Kanban-style dashboard so you can decide what to pursue next.

The project is intentionally **human-in-the-loop**. It automates repetitive discovery and matching work while keeping consequential actions, such as submitting an application on an external ATS, under your control.

> **Important:** Use JobTrack only with accounts and data you are authorized to access. Keep scrape frequency low, respect each platform's terms, and review every application before submission.

## Highlights

| Capability | Description |
| --- | --- |
| **Job discovery** | Search the currently supported source with configurable keywords, locations, and filters. |
| **Resume-aware scoring** | Combine transparent rule-based matching with optional Gemini refinement. |
| **Kanban tracking** | Move opportunities through discovered, matched, applied, interview, rejected, offer, and ignored states. |
| **Resume ingestion** | Upload a PDF or text resume from the dashboard, or paste resume content directly. |
| **Duplicate protection** | Avoid reprocessing postings already stored in the local database. |
| **Offline parser tests** | Validate extraction logic against local LinkedIn-shaped fixtures without an account. |
| **Session reuse** | Persist an authenticated Playwright browser profile for local, manually initiated runs. |

## Technology stack

<div align="center">

[![Python](https://skillicons.dev/icons?i=python)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white&style=for-the-badge)](https://streamlit.io/)
[![SQLite](https://skillicons.dev/icons?i=sqlite)](https://www.sqlite.org/)
[![Playwright](https://img.shields.io/badge/Playwright-2EAD33?logo=playwright&logoColor=white&style=for-the-badge)](https://playwright.dev/python/)
[![Google Gemini](https://img.shields.io/badge/Google%20Gemini-4285F4?logo=google&logoColor=white&style=for-the-badge)](https://ai.google.dev/)
[![GitHub](https://skillicons.dev/icons?i=github)](https://github.com/Samarssj/job-track)

</div>

| Layer | Technologies |
| --- | --- |
| **Interface** | Streamlit, Python |
| **Persistence** | SQLite, SQL schema, local file storage |
| **Automation** | Playwright Chromium, authenticated browser profiles |
| **Matching** | Rule-based keyword scoring, optional Google Gemini refinement |
| **Testing** | Python offline parsing fixtures |

## Architecture

```mermaid
flowchart LR
    U[User] --> UI[Streamlit dashboard]
    UI --> DB[(SQLite database)]
    UI --> RES[Resume loader]
    UI --> PIPE[Scrape and match pipeline]
    PIPE --> SESSION[Playwright browser session]
    SESSION --> LI[LinkedIn scraper]
    SESSION --> SOURCES[Supported job-board sources]
    PIPE --> SCORE[Matching engine]
    RES --> SCORE
    SCORE --> GEMINI{{Optional Gemini refinement}}
    SCORE --> DB
    DB --> UI
```

The dashboard is the primary user interface. The pipeline opens a local Playwright session, retrieves postings through source-specific scrapers, scores each new posting against the saved resume, and writes the result to SQLite. The dashboard then reads the stored jobs and exposes their lifecycle as a Kanban board.

## Workflow

```mermaid
flowchart TD
    A([Start]) --> B[Configure search filters]
    B --> C[Add or upload resume]
    C --> D[Log in manually once]
    D --> E[Run discovery pipeline]
    E --> F[Collect supported postings]
    F --> G{Already tracked?}
    G -- Yes --> H[Skip duplicate]
    G -- No --> I[Extract job description]
    I --> J[Score against resume]
    J --> K[Store job and match result]
    H --> L[Review dashboard]
    K --> L
    L --> M{Worth pursuing?}
    M -- No --> N[Mark ignored or rejected]
    M -- Yes --> O[Move to applied or interview]
    O --> P[Review and submit manually when required]
    N --> Q([Repeat periodically])
    P --> Q
```

## Quick start

### 1. Clone the repository

```bash
git clone https://github.com/Samarssj/job-track.git
cd job-track
```

### 2. Install dashboard dependencies

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
```

### 3. Initialize the local database

```bash
python -m db.database
```

### 4. Launch the dashboard

```bash
streamlit run app/tracker.py
```

Open the local URL printed by Streamlit, upload or paste your resume, and add one or more search filters from the sidebar.

## Enabling local scraping

Scraping is an optional local workflow and requires additional dependencies. It is intentionally separated from the dashboard requirements.

```bash
pip install -r requirements-scraper.txt
playwright install chromium
```

Log in manually once so Playwright can reuse your authenticated session:

```bash
python -c "from scraper.session import first_time_login; first_time_login('https://www.linkedin.com/login')"
```

Then run the pipeline locally:

```bash
python run_pipeline.py
```

For an offline parser check that does not require a LinkedIn account:

```bash
python -m scraper.tests.test_linkedin_parsing
```

## Matching behavior

JobTrack starts with a transparent rule-based score derived from resume and job-description signals. If a resume is present and `GEMINI_API_KEY` is configured, the matcher can optionally request a Gemini refinement for a richer explanation. Without the key, the application continues using its local scoring path.

Set the optional key in your shell without committing it:

```bash
export GEMINI_API_KEY="your_key_here"
```

For a hosted deployment, place the key in the platform's secrets manager instead of a `.env` file or source-controlled configuration.

## Streamlit deployment notes

The dashboard can be deployed to Streamlit hosting, but the current scraper is designed for a persistent local environment. It relies on Playwright Chromium, a reusable authenticated browser profile, and local filesystem state. Streamlit Community Cloud is therefore best treated as a dashboard host rather than the home of the complete scraping worker.

| Deployment target | Recommended role |
| --- | --- |
| **Local machine or persistent VM** | Run Playwright scraping, session reuse, scheduled jobs, and SQLite. |
| **Streamlit hosting** | Run the dashboard and review stored results. |
| **Production backend** | Replace SQLite and local resume storage with persistent database and object storage. |

Before deploying the dashboard, ensure `streamlit` is included in `requirements.txt`, configure secrets, and plan persistent storage for the database and resume data. Never commit `GEMINI_API_KEY`, browser profiles, resumes, or the SQLite database.

## Project structure

```text
job-track/
├── app/
│   └── tracker.py              # Streamlit Kanban dashboard
├── config/
│   ├── resume_loader.py        # PDF/text resume ingestion
│   └── settings.py             # Thresholds and default settings
├── db/
│   ├── database.py             # SQLite data-access layer
│   └── schema.sql              # Database schema
├── matcher/
│   └── scorer.py               # Rule-based and optional Gemini scoring
├── scraper/
│   ├── base_scraper.py         # Scraper interface
│   ├── linkedin_scraper.py     # LinkedIn extraction logic
│   └── session.py              # Playwright session lifecycle
├── run_pipeline.py             # Scrape → score → store orchestration
├── requirements.txt             # Dashboard dependencies
└── requirements-scraper.txt     # Scraper and matcher dependencies
```

## Current status

| Area | Status |
| --- | :---: |
| SQLite schema and data layer | ✅ |
| Streamlit tracker dashboard | ✅ |
| Resume upload and PDF extraction | ✅ |
| Rule-based matching | ✅ |
| Optional Gemini refinement | ✅ |
| **LinkedIn parser and offline fixture test** | ✅ |
| Easy Apply automation | Planned |
| **Indeed scraper integration** | Planned |
| Scheduled runs | Planned |
| Cross-source near-duplicate detection | Planned |

## Responsible automation

JobTrack is built for personal productivity, not high-volume automated applications. Keep runs infrequent, use your own authenticated session, review match explanations, and manually verify application details before submitting. Platform markup and policies change over time, so live scraper behavior should always be checked before relying on it.

## Contributing

Issues and pull requests are welcome. When improving a scraper, include an offline fixture or parser test wherever possible so extraction changes can be reviewed without requiring a live account.

## License

See the repository for the applicable license and contribution terms.

<div align="center"><strong>Built to make the job search more deliberate, searchable, and manageable.</strong></div>
