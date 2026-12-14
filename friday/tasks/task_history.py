"""
Task History - persistent storage for task history.
Capped at max_entries to prevent unbounded growth.
"""

import json
import os
from typing import Any
from datetime import datetime

from friday.tasks.task import Task


class TaskHistory:
    """
    Manages persistent task history with a maximum entry limit.
    """

    def __init__(self, max_entries: int = 200, history_file: str | None = None):
        self.max_entries = max_entries
        self.history_file = history_file
        self._history: list[dict[str, Any]] = []
        self._load()

    def _load(self):
        """Load history from file if it exists."""
        if not self.history_file:
            self.history_file = self._get_default_path()

        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, "r", encoding="utf-8") as f:
                    self._history = json.load(f)
            except (json.JSONDecodeError, IOError):
                self._history = []
        else:
            self._history = []

    def _get_default_path(self) -> str:
        """Get default path for history file."""
        import friday
        base_dir = os.path.dirname(friday.__file__)
        return os.path.join(base_dir, "data", "task_history.json")

    def add_task(self, task: Task):
        """Add a completed task to history."""
        self._history.append(task.to_dict())

        # Trim oldest entries if over limit
        while len(self._history) > self.max_entries:
            self._history.pop(0)

        self._save()

    def get_history(self, limit: int | None = None) -> list[Task]:
        """Get historical tasks, optionally limited."""
        tasks = [Task.from_dict(d) for d in self._history]
        if limit is not None:
            return tasks[-limit:]
        return tasks

    def get_recent(self, count: int = 10) -> list[Task]:
        """Get N most recent completed tasks."""
        return self.get_history(limit=count)

    def clear(self):
        """Clear all history."""
        self._history = []
        self._save()

    def count(self) -> int:
        """Return number of tasks in history."""
        return len(self._history)

    def get_by_id(self, task_id: str) -> Task | None:
        """Find a task by ID."""
        for task_dict in self._history:
            if task_dict.get("id") == task_id:
                return Task.from_dict(task_dict)
        return None

    def get_by_status(self, status: str) -> list[Task]:
        """Get all tasks with a given status."""
        return [
            Task.from_dict(d)
            for d in self._history
            if d.get("status") == status
        ]

    def _save(self):
        """Save history to file."""
        if not self.history_file:
            return

        # Ensure directory exists
        os.makedirs(os.path.dirname(self.history_file), exist_ok=True)

        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self._history, f, indent=2)
        except IOError:
            pass  # Don't fail the main flow for history save

    def to_json(self) -> str:
        """Serialize history to JSON string."""
        return json.dumps(self._history, indent=2)

    @classmethod
    def from_json(cls, json_str: str, max_entries: int = 200) -> "TaskHistory":
        """Create a TaskHistory from JSON string."""
        history = cls(max_entries=max_entries)
        try:
            history._history = json.loads(json_str)
        except json.JSONDecodeError:
            history._history = []
        return history