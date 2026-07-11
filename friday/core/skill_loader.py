from importlib import import_module
from inspect import isclass
from pathlib import Path

from friday.skills.base import BaseSkill


class SkillLoader:

    def load(self):

        skills = []

        skills_dir = Path(__file__).parent.parent / "skills"

        for file in skills_dir.glob("*.py"):

            if file.stem.startswith("_"):
                continue

            if file.stem == "base":
                continue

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

        return skills
    