"""
services/browser_service.py

Thin wrapper around Playwright for stateful browser control.

Unlike every other service in this project, this one is stateful on
purpose: browser actions are inherently sequential (open, then click,
then type - not independent one-off requests like a weather lookup),
so the browser/page is held open across calls instead of being
recreated each time.
"""

from __future__ import annotations

import os
import urllib.parse
from typing import Optional

from playwright.sync_api import (
    sync_playwright,
    TimeoutError as PlaywrightTimeoutError,
)


class BrowserService:

    def __init__(self, headless: bool = False):

        self.headless = headless

        self._playwright = None
        self._browser = None
        self._page = None

    def _ensure_page(self):

        if self._page is not None:
            return

        profile_path = r"C:\Users\mohdi\FRIDAY\OperaProfile"

        os.makedirs(profile_path, exist_ok=True)

        self._playwright = sync_playwright().start()

        context = self._playwright.chromium.launch_persistent_context(

            user_data_dir=profile_path,

            executable_path=r"C:\Users\mohdi\AppData\Local\Programs\Opera GX\opera.exe",

            headless=self.headless,

            args=[
                "--no-first-run",
                "--no-default-browser-check",
            ],

        )

        self._browser = context

        if context.pages:

            self._page = context.pages[0]

        else:

            self._page = context.new_page()

    def open(self, url: Optional[str] = None) -> tuple[bool, str]:

        self._ensure_page()

        target = (url or "").strip() or "https://www.google.com"

        if not target.startswith(("http://", "https://")):
            target = "https://" + target

        try:

            self._page.goto(
                target,
                wait_until="domcontentloaded",
                timeout=15000,
            )

            return True, f"Opened {target}"

        except PlaywrightTimeoutError:

            return False, f"Timed out trying to open {target}."

        except Exception as exc:

            return False, f"Couldn't open {target}: {exc}"

    def search(self, query: str) -> tuple[bool, str]:

        url = (
            f"https://www.google.com/search?q="
            f"{urllib.parse.quote(query)}"
        )

        success, _ = self.open(url)

        if success:
            return True, f"Searched for '{query}'."

        return False, f"Couldn't search for '{query}'."

    def click(self, target_text: str) -> tuple[bool, str]:

        self._ensure_page()

        try:

            self._page.get_by_text(
                target_text,
                exact=False,
            ).first.click(timeout=5000)

            return True, f"Clicked '{target_text}'."

        except PlaywrightTimeoutError:

            return False, (
                f"Couldn't find anything matching "
                f"'{target_text}'."
            )

        except Exception as exc:

            return False, f"Click failed: {exc}"

    def type_text(self, text: str) -> tuple[bool, str]:

        self._ensure_page()

        try:

            self._page.keyboard.type(text)

            return True, f"Typed '{text}'."

        except Exception as exc:

            return False, f"Typing failed: {exc}"

    def scroll(
        self,
        direction: str = "down",
        amount: int = 600,
    ) -> tuple[bool, str]:

        self._ensure_page()

        delta = amount if direction == "down" else -amount

        try:

            self._page.evaluate(
                f"window.scrollBy(0, {delta})"
            )

            return True, f"Scrolled {direction}."

        except Exception as exc:

            return False, f"Scroll failed: {exc}"

    def close(self):

        if self._browser:

            self._browser.close()

            self._playwright.stop()

            self._browser = None
            self._page = None
            self._playwright = None

            return True, "Browser closed."

        return True, "No browser was open."
    