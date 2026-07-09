"""
core/skill_manager.py

Registers skills under a route name and executes them on demand.

Two failure modes are handled deliberately differently:

    - A skill registered without the right interface is a *code* bug.
      It should fail loudly and immediately, at startup (register()),
      instead of silently surfacing as an AttributeError the first
      time a user happens to trigger that route.

    - A skill raising an exception *during* execution is a *runtime*
      hiccup — a bad launch target, a network timeout, whatever.
      One broken skill should never be able to take down the whole
      assistant. execute() catches, logs, and returns None instead
      of propagating.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class SkillManager:

    def __init__(self):
        self.skills = {}

    def register(self, name, skill):
        """
        Register a skill under a route name.

        Raises TypeError immediately if `skill` doesn't implement
        execute(prompt) — this is what catches an interface mismatch
        at boot, rather than at the moment a user happens to trigger
        that route.
        """
        if not callable(getattr(skill, "execute", None)):
            raise TypeError(
                f"Skill '{name}' ({type(skill).__name__}) must implement "
                f"an execute(prompt) method to be registered."
            )

        if name in self.skills:
            logger.warning(
                "Route '%s' was already registered to %s — overwriting with %s.",
                name, type(self.skills[name]).__name__, type(skill).__name__,
            )

        self.skills[name] = skill
        logger.debug("Registered skill '%s' -> %s", name, type(skill).__name__)

    def execute(self, name, prompt):
        """
        Run the skill registered under `name` with `prompt`.

        Returns None if no skill is registered for `name` (same as
        before), or if the skill raises during execution (new — the
        error is logged, never allowed to propagate to the caller).
        """
        skill = self.skills.get(name)

        if skill is None:
            logger.warning("No skill registered for route '%s'.", name)
            return None

        try:
            return skill.execute(prompt)
        except Exception:
            logger.exception("Skill '%s' raised while handling: %r", name, prompt)
            return None

    def list_skills(self):
        """Currently registered route names — useful for debugging, and
        a small head start toward the auto-discovery item on your roadmap."""
        return sorted(self.skills.keys())