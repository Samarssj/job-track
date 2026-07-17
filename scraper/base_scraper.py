"""
scraper/base_scraper.py
Common interface every job-board scraper implements, so the pipeline
(matcher, apply layer, tracker) doesn't care which source a job came from.
"""
from abc import ABC, abstractmethod


class BaseScraper(ABC):
    source_name: str = "base"

    def __init__(self, playwright_page):
        """playwright_page: an already-authenticated Playwright Page object.
        Auth is handled once at session start (see scraper/session.py), not per-scraper —
        keeps login/2FA/CAPTCHA handling in one place."""
        self.page = playwright_page

    @abstractmethod
    def search(self, keywords: str, location: str = "") -> list[dict]:
        """Run a search and return a list of raw job dicts with at least:
        title, company, location, url, description, posted_date, external_id.
        Should NOT insert into the DB — that's the pipeline's job, so scrapers
        stay easily testable/mockable."""
        raise NotImplementedError

    def normalize(self, raw_job: dict) -> dict:
        """Common cleanup shared by all sources — override to extend, not replace."""
        return {
            "source": self.source_name,
            "external_id": raw_job.get("external_id"),
            "title": (raw_job.get("title") or "").strip(),
            "company": (raw_job.get("company") or "").strip(),
            "location": (raw_job.get("location") or "").strip(),
            "url": raw_job.get("url"),
            "description": (raw_job.get("description") or "").strip(),
            "posted_date": raw_job.get("posted_date"),
        }
