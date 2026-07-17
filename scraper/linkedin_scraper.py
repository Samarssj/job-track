"""
scraper/linkedin_scraper.py
LinkedIn job search scraper. Targets the AUTHENTICATED jobs-search view (this
scraper always runs against a logged-in session — see scraper/session.py).

IMPORTANT: LinkedIn randomizes several class names on this page per page-load
(e.g. the outer <ul>, the title <a>, the company <span> all get a fresh
hashed class each time — something like "TaOWNlCfmxemNbyeMRmIbMzoksXTajgtiQ").
Those hashed classes are NOT usable as selectors, ever. Only structural/
semantic classes and data-* attributes are stable across loads:
  - card:      li.scaffold-layout__list-item[data-occludable-job-id]
  - job id:    data-job-id attribute on div.job-card-container
  - title:     a.job-card-container__link (title text is in its <strong>)
  - company:   div.artdeco-entity-lockup__subtitle
  - location:  ul.job-card-container__metadata-wrapper li
If scraping breaks again, re-save debug artifacts and diff against these
structural selectors first — don't grab whatever class happens to be on the
element, check whether it looks hashed/random before relying on it.
"""
import time
from pathlib import Path
from urllib.parse import urlencode, urljoin
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from scraper.base_scraper import BaseScraper

DEBUG_DIR = Path(__file__).parent / "debug_output"


class LinkedInScraper(BaseScraper):
    source_name = "linkedin"
    BASE_URL = "https://www.linkedin.com/jobs/search/"
    CARD_SELECTOR = "li.scaffold-layout__list-item[data-occludable-job-id]"

    def search(self, keywords: str, location: str = "") -> list[dict]:
        params = {"keywords": keywords, "location": location, "f_TPR": "r86400"}  # last 24h
        url = f"{self.BASE_URL}?{urlencode(params)}"

        # NOTE: default goto() waits for the "load" event, but LinkedIn's
        # authenticated app keeps background connections open (presence
        # pings, analytics beacons, websockets) that can prevent "load"
        # from ever firing even once the page is fully visible/usable.
        # domcontentloaded fires reliably; wait_for_selector below is the
        # real readiness check anyway.
        try:
            self.page.goto(url, wait_until="domcontentloaded", timeout=30000)
        except PlaywrightTimeoutError:
            self._save_debug_artifacts("goto_timed_out")
            raise

        try:
            self.page.wait_for_selector(self.CARD_SELECTOR, timeout=15000)
        except PlaywrightTimeoutError:
            self._save_debug_artifacts("results_list_not_found")
            raise

        # Scroll to load more results (LinkedIn lazy-loads the list)
        for _ in range(3):
            self.page.mouse.wheel(0, 2000)
            time.sleep(1.5)

        return self.parse_results()

    def _save_debug_artifacts(self, label: str):
        """Dump a screenshot + full HTML + the URL we ended up on, so a
        selector failure is diagnosable after the fact — whether the run
        was headless or not, and whether or not anyone was watching live.
        Never lets a debug-capture failure mask the original error."""
        DEBUG_DIR.mkdir(exist_ok=True)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        try:
            screenshot_path = DEBUG_DIR / f"{label}_{timestamp}.png"
            self.page.screenshot(path=str(screenshot_path), full_page=True)

            html_path = DEBUG_DIR / f"{label}_{timestamp}.html"
            html_path.write_text(self.page.content(), encoding="utf-8")

            print(f"  [debug] Saved failure artifacts:\n"
                  f"    {screenshot_path}\n"
                  f"    {html_path}\n"
                  f"    current URL: {self.page.url}")
        except Exception as e:
            print(f"  [debug] Could not save debug artifacts: {e}")

    def parse_results(self) -> list[dict]:
        """Extract job cards from whatever's currently loaded on self.page.
        Split out from search() so it can be tested against a local mock
        HTML fixture without hitting the live site or navigating anywhere —
        just load a page and call this directly."""
        cards = self.page.query_selector_all(self.CARD_SELECTOR)
        raw_jobs = []
        for card in cards:
            try:
                link_el = card.query_selector("a.job-card-container__link")
                if not link_el:
                    continue  # no link = nothing to track back to, skip

                title_el = link_el.query_selector("strong")
                company_el = card.query_selector("div.artdeco-entity-lockup__subtitle")
                location_el = card.query_selector("ul.job-card-container__metadata-wrapper li")

                # job id lives on data-job-id (falls back to the <li>'s
                # data-occludable-job-id) — no more guessing it out of the URL
                job_id_container = card.query_selector("div.job-card-container[data-job-id]")
                external_id = (
                    job_id_container.get_attribute("data-job-id")
                    if job_id_container
                    else card.get_attribute("data-occludable-job-id")
                )

                href = link_el.get_attribute("href")
                full_url = urljoin("https://www.linkedin.com", href).split("?")[0] if href else None

                raw_jobs.append({
                    "external_id": external_id,
                    "title": title_el.inner_text().strip() if title_el else None,
                    "company": company_el.inner_text().strip() if company_el else None,
                    "location": location_el.inner_text().strip() if location_el else None,
                    "url": full_url,
                    "description": None,  # requires opening the job detail page; fetch lazily in matcher stage
                    "posted_date": None,
                })
            except Exception as e:
                print(f"  [linkedin] skipped a card: {e}")
                continue

        return [self.normalize(j) for j in raw_jobs if j.get("url")]

    def fetch_description(self, job_url: str) -> str:
        """Open a job's detail page to pull full description text.
        Called lazily (only for jobs that pass an initial title/company filter)
        to keep request volume down."""
        self.page.goto(job_url, wait_until="domcontentloaded", timeout=30000)

        # jobs-description__details was confirmed on the two-pane search
        # results view; the standalone /jobs/view/{id}/ page may render
        # slightly differently, so try a couple of known variants before
        # giving up.
        for selector in (
            "div.jobs-description__details",
            "div.jobs-description-content__text",
            "div.jobs-box__html-content",
        ):
            try:
                self.page.wait_for_selector(selector, timeout=5000)
                el = self.page.query_selector(selector)
                if el:
                    return el.inner_text()
            except PlaywrightTimeoutError:
                continue

        self._save_debug_artifacts("description_not_found")
        return ""