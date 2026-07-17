"""config/settings.py — central knobs for the whole pipeline."""

# How aggressively to scrape. Keep this conservative — a few runs a day,
# not continuous polling, to stay well under the radar of bot detection.
SCRAPE_INTERVAL_HOURS = 6

# Minimum match score (0-100) before a job is surfaced as "worth applying to"
MATCH_THRESHOLD = 60

# Minimum score before Easy Apply automation is allowed to run unattended.
# Keep this higher than MATCH_THRESHOLD — only auto-apply to strong matches.
AUTO_APPLY_THRESHOLD = 80

# Resume path is owned by config/resume_loader.py (RESUME_PATH there) —
# not duplicated here, since resolving it two places invites drift.

# Default search filters — seed rows for search_filters table
DEFAULT_FILTERS = [
    {"name": "AI Engineer roles", "keywords": "AI Engineer OR Machine Learning Engineer",
     "location": "India", "source": "linkedin"},
]
