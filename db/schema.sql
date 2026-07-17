-- Job Tracker Database Schema

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,                  -- 'linkedin', 'indeed', etc.
    external_id TEXT,                      -- job ID/URL slug from the source site
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    location TEXT,
    url TEXT UNIQUE NOT NULL,
    description TEXT,
    posted_date TEXT,
    scraped_at TEXT DEFAULT CURRENT_TIMESTAMP,

    -- Matching
    match_score REAL,                      -- 0-100 from the matcher engine
    match_details TEXT,                    -- JSON blob: matched skills, gaps, etc.

    -- Pipeline status
    status TEXT DEFAULT 'discovered',      -- discovered, matched, applied, interview, rejected, offer, ignored
    apply_method TEXT,                     -- 'easy_apply', 'external_redirect', 'manual'
    applied_at TEXT,
    notes TEXT,

    UNIQUE(url)
);

CREATE TABLE IF NOT EXISTS search_filters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    keywords TEXT NOT NULL,                -- e.g. "AI Engineer, Machine Learning Engineer"
    location TEXT,
    source TEXT NOT NULL,
    active INTEGER DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS application_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL,
    event TEXT NOT NULL,                   -- 'scraped', 'matched', 'applied', 'status_change'
    detail TEXT,
    timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (job_id) REFERENCES jobs(id)
);

CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_match_score ON jobs(match_score);
