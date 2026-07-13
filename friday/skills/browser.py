"""
skills/browser.py

Interprets browser control commands and delegates the actual
Playwright automation to BrowserService.

Handles ONE action per message. "Open chrome, go to youtube, then
search cats" as a single combined request isn't supported yet - that
needs multi-step planning, which the current Planner doesn't do (it
builds a single-task plan per prompt, per planner/planner.py). Send
these as separate messages for now: "go to youtube.com", then
separately "search for cats".
"""

from __future__ import annotations

import re
from typing import Optional

from friday.skills.base import BaseSkill
from friday.services.browser_service import BrowserService

_CLOSE_PATTERN = re.compile(r"^close\s+(?:the\s+)?browser$", re.IGNORECASE)
_SEARCH_PATTERN = re.compile(r"^search\s+(?:for\s+)?(.+)$", re.IGNORECASE)
_SCROLL_PATTERN = re.compile(r"^scroll\s+(up|down)$", re.IGNORECASE)
_CLICK_PATTERN = re.compile(r"^click\s+(?:on\s+)?(?:the\s+)?(.+)$", re.IGNORECASE)
_TYPE_PATTERN = re.compile(r"^type\s+(.+)$", re.IGNORECASE)
_OPEN_PATTERN = re.compile(r"^(?:open\s+browser(?:\s+and\s+go\s+to)?|go\s+to|navigate\s+to|open)\s*(.*)$",re.IGNORECASE)
_BACK_PATTERN = re.compile(r"^(go )?back$", re.IGNORECASE)

_FORWARD_PATTERN = re.compile(r"^(go )?forward$", re.IGNORECASE)

_REFRESH_PATTERN = re.compile(r"^(refresh|reload)( page)?$", re.IGNORECASE)
_NEW_TAB_PATTERN = re.compile(
    r"^(new tab|open new tab)$",
    re.IGNORECASE
)
_SWITCH_TAB_PATTERN = re.compile(
    r"^(switch to|go to)\s+tab\s+(\d+)$",
    re.IGNORECASE,
)


class BrowserSkill(BaseSkill):

    def __init__(self, browser_service: Optional[BrowserService] = None):
        self.browser_service = browser_service or BrowserService()

    @property
    def name(self):
        return "browser"

    def execute(self, prompt):
        text = prompt.strip()

        if _CLOSE_PATTERN.match(text):
            _, msg = self.browser_service.close()
            return msg
        match = _BACK_PATTERN.match(text)

        if match:
            _, msg = self.browser_service.back()
            return msg
        match = _FORWARD_PATTERN.match(text)

        if match:
         _, msg = self.browser_service.forward()
         return msg
        match = _REFRESH_PATTERN.match(text)

        if match:
          _, msg = self.browser_service.refresh()
          return msg
        match = _SEARCH_PATTERN.match(text)
        if match:
            _, msg = self.browser_service.search(match.group(1).strip())
            return msg

        match = _SCROLL_PATTERN.match(text)
        if match:
            _, msg = self.browser_service.scroll(match.group(1).lower())
            return msg

        match = _CLICK_PATTERN.match(text)
        if match:
            _, msg = self.browser_service.click(match.group(1).strip())
            return msg

        match = _TYPE_PATTERN.match(text)
        if match:
            _, msg = self.browser_service.type_text(match.group(1).strip())
            return msg
        match = _NEW_TAB_PATTERN.match(text)

        if match:

           _, msg = self.browser_service.new_tab()

           return msg
        match = _SWITCH_TAB_PATTERN.match(text)

        if match:

           _, msg = self.browser_service.switch_tab(
            int(match.group(2))
            )

           return msg

        match = _OPEN_PATTERN.match(text)
        if match:
            _, msg = self.browser_service.open(match.group(1).strip() or None)
            return msg

        return (
            "I didn't understand that browser command. Try 'go to <site>', "
            "'search for <query>', 'click <text>', 'scroll down', 'type <text>', "
            "or 'close browser'."
        )
    