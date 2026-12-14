"""
Plan Validator - validates execution plans from the LLM.
Only allows safe, predefined actions.
"""

from typing import Any
from friday.tasks.task import Task


class PlanValidator:
    """
    Validates LLM-generated execution plans.
    Only allows specific skills and actions for safety.
    """

    # Allowed skills and their allowed actions
    ALLOWED_SKILLS = {
        "browser": {"open", "search", "click", "type", "scroll", "back", "forward", "refresh"},
        "app": {"open", "launch"},
        "web_search": {"search"},
    }

    # Required args for each (skill, action) pair - for validation
    REQUIRED_ARGS: dict[tuple[str, str], list[str]] = {
        ("browser", "open"): ["url"],
        ("browser", "search"): ["query"],
        ("app", "open"): ["app"],
    }

    def __init__(self, max_tasks: int = 200):
        self.max_tasks = max_tasks

    def validate_plan(self, tasks: list[Task]) -> tuple[bool, str | None]:
        """
        Validate a list of tasks from a plan.

        Returns:
            (True, None) if valid
            (False, "error message") if invalid
        """
        if not tasks:
            return False, "Plan contains no tasks"

        if len(tasks) > self.max_tasks:
            return False, f"Plan exceeds maximum tasks ({self.max_tasks})"

        for i, task in enumerate(tasks):
            error = self.validate_task(task)
            if error:
                return False, f"Task {i+1}: {error}"

        return True, None

    def validate_task(self, task: Task) -> str | None:
        """
        Validate a single task.

        Returns error message if invalid, None if valid.
        """
        # Check skill is allowed
        if task.skill not in self.ALLOWED_SKILLS:
            return f"Skill '{task.skill}' is not allowed"

        # Check action is allowed for this skill
        if task.action not in self.ALLOWED_SKILLS[task.skill]:
            allowed = ", ".join(sorted(self.ALLOWED_SKILLS[task.skill]))
            return f"Action '{task.action}' is not allowed for skill '{task.skill}'. Allowed: {allowed}"

        # Check required args exist
        key = (task.skill, task.action)
        if key in self.REQUIRED_ARGS:
            for arg in self.REQUIRED_ARGS[key]:
                if arg not in task.args or task.args[arg] is None:
                    return f"Missing required arg '{arg}' for {task.skill}.{task.action}"

        # Validate arg values
        if not self._validate_args(task.skill, task.action, task.args):
            return f"Invalid arguments for {task.skill}.{task.action}"

        # Validate URL for browser.open
        if task.skill == "browser" and task.action == "open":
            url = task.args.get("url", "")
            if not self._is_valid_url(url):
                return f"Invalid URL for browser.open: {url}"

        return None

    def _validate_args(self, skill: str, action: str, args: dict[str, Any]) -> bool:
        """Validate arguments for a skill action."""
        if not isinstance(args, dict):
            return False

        # Check no unexpected args (optional strictness)
        if skill == "browser":
            allowed_args = {"url", "query", "text", "direction", "index"}
            if not all(k in allowed_args for k in args.keys()):
                return False

        if skill == "app":
            allowed_args = {"app"}
            if not all(k in allowed_args for k in args.keys()):
                return False

        return True

    def _is_valid_url(self, url: str) -> bool:
        """
        Validate URL for browser.open action.
        According to requirements: webbrowser.open is used for simple opens.
        """
        if not url:
            return False

        url_lower = url.lower().strip()

        # Allow known sites (will be handled by browser_service)
        known_sites = {
            "youtube", "google", "github", "reddit", "gmail",
            "wikipedia", "twitter", "x", "facebook",
            "linkedin", "stackoverflow",
        }

        # Check if it's a known site name
        if url_lower in known_sites:
            return True

        # Check if it looks like a URL
        if "://" in url_lower:
            return url_lower.startswith(("http://", "https://"))

        # Check if it contains a dot (domain-like)
        if "." in url_lower and " " not in url_lower:
            return True

        # It might be a search query - those are allowed
        # The browser_service will convert to a search URL
        return True  # Allow search queries to pass through