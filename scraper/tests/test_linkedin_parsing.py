"""
scraper/tests/test_linkedin_parsing.py
Tests the scraper's DOM parsing logic against a local mock HTML fixture —
no network, no live LinkedIn session. Doesn't test that LinkedIn's real
selectors still match production markup (they drift over time), only that
the parsing code itself is correct given markup shaped like theirs.

Run with: python -m scraper.tests.test_linkedin_parsing
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.append(str(Path(__file__).parent.parent.parent))
from scraper.linkedin_scraper import LinkedInScraper

FIXTURE = Path(__file__).parent / "fixtures" / "mock_linkedin_search.html"


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(f"file://{FIXTURE}")

        scraper = LinkedInScraper(page)
        jobs = scraper.parse_results()

        browser.close()

    print(f"Parsed {len(jobs)} job(s) from fixture (5 cards in fixture, 1 is a deliberate skip-case)\n")
    for j in jobs:
        print(f"  - {j['title']!r} @ {j['company']!r} | {j['location']!r} | id={j['external_id']} | {j['url']}")

    # --- Assertions ---
    assert len(jobs) == 4, f"expected 4 valid jobs (5 cards minus 1 linkless ghost listing), got {len(jobs)}"

    titles = [j["title"] for j in jobs]
    assert "AI Engineer" in titles
    assert "Machine Learning Engineer" in titles
    assert "Python Developer" in titles
    assert "Senior Backend Engineer" in titles, "whitespace-heavy title should still be captured and stripped"

    # location missing on one card -> normalize() coerces missing fields to "", not None
    python_dev = next(j for j in jobs if j["title"] == "Python Developer")
    assert python_dev["location"] == "", "missing location should normalize to '', not crash or stay None"

    # whitespace normalization on the promoted card
    senior = next(j for j in jobs if j["title"] == "Senior Backend Engineer")
    assert senior["title"] == "Senior Backend Engineer", "title should be stripped of surrounding whitespace/newlines"

    # URL should have query params stripped (refId, promoted, etc.) and
    # resolved from the relative href LinkedIn actually serves
    ai_eng = next(j for j in jobs if j["title"] == "AI Engineer")
    assert ai_eng["url"] == "https://www.linkedin.com/jobs/view/987654321/", \
        f"query params should be stripped, got {ai_eng['url']}"
    assert "?" not in ai_eng["url"]

    # external_id now comes from data-job-id, not parsed out of the URL
    assert ai_eng["external_id"] == "987654321", f"expected data-job-id value, got {ai_eng['external_id']}"

    # normalize() applied source field correctly
    assert all(j["source"] == "linkedin" for j in jobs)

    # the ghost listing (no link) must be silently skipped, not error out
    assert "Ghost Listing With No Link" not in titles

    print("\nAll parsing assertions passed.")


if __name__ == "__main__":
    run()
