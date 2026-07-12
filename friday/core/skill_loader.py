from importlib import import_module
from inspect import isclass
from pathlib import Path
import logging

from friday.skills.base import BaseSkill

logger = logging.getLogger(__name__)


class SkillLoader:

    def load(self):
        skills = []

        skills_dir = Path(__file__).parent.parent / "skills"

        for file in skills_dir.glob("*.py"):

            if file.stem.startswith("_"):
                continue

            if file.stem == "base":
                continue

            try:
                module = import_module(
                    f"friday.skills.{file.stem}"
                )

                for obj in module.__dict__.values():
                    if (
                        isclass(obj)
                        and issubclass(obj, BaseSkill)
                        and obj is not BaseSkill
                    ):
                        skills.append(obj())

            except Exception:
                # One broken skill file (missing dependency, typo,
                # bad constructor) should never prevent every other
                # skill from loading, or stop Friday from starting.
                logger.exception(
                    "Failed to load skill file '%s' - skipping.",
                    file.name,
                )
                continue

        return skills
    