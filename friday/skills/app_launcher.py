from __future__ import annotations

import re

from friday.skills.base import BaseSkill
from friday.services.app_service import AppService


class AppLauncherSkill(BaseSkill):

    def __init__(self):
        self.service = AppService()

    @property
    def name(self):
        return "app"

    def execute(self, prompt: str):

        text = prompt.strip()

        # Refresh app index
        if re.fullmatch(
            r"(refresh|reindex|rescan)\s+apps?",
            text,
            flags=re.IGNORECASE,
        ):

            count = self.service.refresh()

            return (
                f"Application index refreshed successfully.\n"
                f"Indexed {count} applications."
            )

        # Launch application
        match = re.match(
            r"(?:open|launch|run|start)\s+(.+)",
            text,
            flags=re.IGNORECASE,
        )

        if not match:
            return "Sir, which application should I open?"

        app = match.group(1).strip()

        success, message = self.service.launch(app)

        return message
    