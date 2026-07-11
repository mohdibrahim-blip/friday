from abc import ABC, abstractmethod


class BaseSkill(ABC):

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique route name for the skill."""
        pass

    @abstractmethod
    def execute(self, prompt: str):
        """Execute the skill."""
        pass