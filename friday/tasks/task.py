"""
Task dataclass for the TaskManager.
"""

from dataclasses import dataclass, field
from typing import Any
import uuid
import time


@dataclass
class Task:
    """A single task in the execution queue."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    skill: str = ""
    action: str = ""
    args: dict[str, Any] = field(default_factory=dict)
    status: str = "queued"  # queued, running, done, failed, cancelled
    priority: int = 1
    depends_on: list[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    started_at: float | None = None
    completed_at: float | None = None
    result: Any = None
    error: str | None = None

    def to_dict(self) -> dict:
        """Serialize task to dictionary for JSON storage."""
        return {
            "id": self.id,
            "skill": self.skill,
            "action": self.action,
            "args": self.args,
            "status": self.status,
            "priority": self.priority,
            "depends_on": self.depends_on,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "result": str(self.result) if self.result else None,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        """Create a Task from a dictionary."""
        task = cls(
            id=data.get("id", str(uuid.uuid4())[:8]),
            skill=data.get("skill", ""),
            action=data.get("action", ""),
            args=data.get("args", {}),
            status=data.get("status", "queued"),
            priority=data.get("priority", 1),
            depends_on=data.get("depends_on", []),
            created_at=data.get("created_at", time.time()),
            started_at=data.get("started_at"),
            completed_at=data.get("completed_at"),
            result=data.get("result"),
            error=data.get("error"),
        )
        return task