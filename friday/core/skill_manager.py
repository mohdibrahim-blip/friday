"""
core/skill_manager.py

Registers and executes FRIDAY skills.
"""

from __future__ import annotations

import logging

from friday.skills.base import BaseSkill

logger = logging.getLogger(__name__)


class SkillManager:

    def __init__(self):

        self.skills = {}

    def register(self, skill: BaseSkill):

        if not isinstance(skill, BaseSkill):
            raise TypeError(
                f"{type(skill).__name__} must inherit BaseSkill."
            )

        self.skills[skill.name] = skill

        logger.info("Loaded Skill -> %s", skill.name)

    def execute(self, name: str, prompt: str):

        skill = self.skills.get(name)

        if skill is None:

            logger.warning(
                "No skill registered for '%s'.",
                name
            )

            return None

        try:

            return skill.execute(prompt)

        except Exception:

            logger.exception(
                "Skill '%s' crashed.",
                name
            )

            return None

    # ---------------------------------------
    # NEW METHODS
    # ---------------------------------------

    def has_skill(self, name: str) -> bool:

        return name in self.skills

    def get_skill(self, name: str):

        return self.skills.get(name)

    def list_skills(self):

        return list(self.skills.keys())

    def count(self):

        return len(self.skills)
    