"""
planner/models.py

Shared planning models.

Planner never executes anything.
It only produces structured execution plans.
"""

from dataclasses import dataclass, field
from typing import Any
import uuid


@dataclass
class Task:

    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])

    skill: str = ""

    action: str = ""

    args: dict[str, Any] = field(default_factory=dict)

    status: str = "pending"

    priority: int = 1

    depends_on: list[str] = field(default_factory=list)


@dataclass
@dataclass
class ExecutionPlan:

    tasks: list[Task] = field(default_factory=list)

    reasoning: str = ""

    success: bool = True

    def add(self, task: Task):

        self.tasks.append(task)

    def __iter__(self):

        return iter(self.tasks)

    def __len__(self):

        return len(self.tasks)