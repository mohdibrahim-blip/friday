"""
planner/models.py

Shared planning models.

Planner never executes anything.
It only produces structured execution plans.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Task:
    """
    Represents one executable action.
    """

    skill: str
    action: str
    args: dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionPlan:
    """
    A sequence of tasks.
    """

    tasks: list[Task] = field(default_factory=list)

    def add(self, task: Task):
        self.tasks.append(task)

    def __len__(self):
        return len(self.tasks)

    def __iter__(self):
        return iter(self.tasks)