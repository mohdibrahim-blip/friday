"""
core/skill_manager.py

Registers and executes FRIDAY skills.
Every skill must inherit BaseSkill.
"""

from __future__ import annotations

import logging

from friday.skills.base import BaseSkill

logger = logging.getLogger(__name__)


class SkillManager:

    def __init__(self):
        self.skills = {}

    def register(self, skill: BaseSkill):
        """
        Register a skill.

        Example:
            self.skill_manager.register(CalculatorSkill())
        """

        if not isinstance(skill, BaseSkill):
            raise TypeError(
                f"{type(skill).__name__} must inherit BaseSkill."
            )

        if skill.name in self.skills:
            logger.warning(
                "Skill '%s' already registered. Overwriting.",
                skill.name,
            )

        self.skills[skill.name] = skill

        logger.info(
            "Loaded Skill -> %s",
            skill.name,
        )

    def execute(self, name: str, prompt: str):
        """
        Execute a registered skill.
        Returns None if the skill doesn't exist
        or fails during execution.
        """

        skill = self.skills.get(name)

        if skill is None:
            logger.warning(
                "No skill registered for '%s'.",
                name,
            )
            return None

        try:
            return skill.execute(prompt)

        except Exception:
            logger.exception(
                "Skill '%s' crashed while handling '%s'.",
                name,
                prompt,
            )
            return None

    def has_skill(self, name: str) -> bool:
        """Check if a skill exists."""
        return name in self.skills

    def get_skill(self, name: str):
        """Return a skill object."""
        return self.skills.get(name)

    def unregister(self, name: str):
        """Remove a registered skill."""
        self.skills.pop(name, None)

    def clear(self):
        """Remove every registered skill."""
        self.skills.clear()

    def list_skills(self):
        """Return all registered skill names."""
        return sorted(self.skills.keys())

    def count(self):
        """Return total registered skills."""
        return len(self.skills)
    