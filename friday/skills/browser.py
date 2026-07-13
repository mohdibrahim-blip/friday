from __future__ import annotations

from typing import Optional

from friday.skills.base import BaseSkill
from friday.services.browser_service import BrowserService


class BrowserSkill(BaseSkill):

    def __init__(self, browser_service: Optional[BrowserService] = None):
        self.browser_service = browser_service or BrowserService()

    @property
    def name(self):
        return "browser"

    def execute(self, prompt):

        # ----------------------------------------
        # OLD MODE
        # Called directly by Router
        # ----------------------------------------

        if isinstance(prompt, str):

            return self.browser_service.open(prompt)[1]

        # ----------------------------------------
        # NEW AI PLANNER MODE
        # prompt is now a dict:
        #
        # {
        #     "action":"search",
        #     "args":{"query":"cats"}
        # }
        # ----------------------------------------

        action = prompt["action"]
        args = prompt.get("args", {})

        if action == "open":
            return self.browser_service.open(
                args.get("url")
            )[1]

        elif action == "search":
            return self.browser_service.search(
                args.get("query")
            )[1]

        elif action == "click":
            return self.browser_service.click(
                args.get("text")
            )[1]

        elif action == "type":
            return self.browser_service.type_active(
                args.get("text")
            )[1]

        elif action == "scroll":
            return self.browser_service.scroll(
                args.get("direction", "down")
            )[1]

        elif action == "back":
            return self.browser_service.back()[1]

        elif action == "forward":
            return self.browser_service.forward()[1]

        elif action == "refresh":
            return self.browser_service.refresh()[1]

        elif action == "new_tab":
            return self.browser_service.new_tab()[1]

        elif action == "switch_tab":
            return self.browser_service.switch_tab(
                args.get("index", 0)
            )[1]

        elif action == "next_tab":
            return self.browser_service.next_tab()[1]

        elif action == "previous_tab":
            return self.browser_service.previous_tab()[1]

        elif action == "close":
            return self.browser_service.close()[1]

        return f"Unknown browser action: {action}"