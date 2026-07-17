"""
scraper/session.py
Handles the ONE login per platform, with a persisted browser profile so you're
not re-authenticating (and tripping 2FA/CAPTCHA) on every run.

Uses your own logged-in session intentionally — this automates actions you
could do by hand, at human-like pace, rather than mass unauthenticated scraping.
Still: expect LinkedIn/Indeed to rate-limit or challenge automated sessions.
Keep run frequency low (a few times a day, not continuous polling) and add
delays between actions (see config/settings.py).
"""
from playwright.sync_api import sync_playwright
from pathlib import Path

PROFILE_DIR = Path(__file__).parent / ".browser_profile"


class BrowserSession:
    def __init__(self, headless: bool = False):
        self.headless = headless
        self._pw = None
        self.context = None

    def __enter__(self):
        self._pw = sync_playwright().start()
        # persistent context = cookies/session survive between runs,
        # so you log in manually ONCE and it's reused after that.
        self.context = self._pw.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=self.headless,
            slow_mo=150,  # gentle pacing, less bot-like
        )
        return self.context

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.context:
            self.context.close()
        if self._pw:
            self._pw.stop()


def first_time_login(url: str):
    """Run this once per platform (LinkedIn, Indeed) with headless=False,
    log in manually in the opened window, then close it. The session
    persists in .browser_profile/ for all future headless runs."""
    with BrowserSession(headless=False) as context:
        page = context.new_page()
        page.goto(url)
        input(f"Log in to {url} in the opened browser window, then press Enter here...")
        print("Session saved. Future runs can use headless=True.")
