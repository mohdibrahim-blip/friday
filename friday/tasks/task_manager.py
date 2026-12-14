"""
TaskManager - Orchestrates task execution with queue, worker thread, and history.
"""

import queue
import threading
import time
from typing import Any

from friday.tasks.task import Task
from friday.tasks.plan_validator import PlanValidator
from friday.tasks.task_history import TaskHistory
from friday.executor.executor import Executor
from friday.planner.models import ExecutionPlan


class TaskManager:
    """
    Manages a queue of tasks for execution.

    - Sequential execution with states
    - Persistent history (capped at 200 tasks)
    - Worker thread separate from main pipeline
    - Plan validation
    """

    def __init__(
        self,
        executor: Executor | None = None,
        skill_manager: Any | None = None,
        max_history: int = 200,
    ):
        self.executor = executor
        self.skill_manager = skill_manager

        # Task queue for worker thread
        self._task_queue: queue.Queue[Task] = queue.Queue()

        # History
        self._history = TaskHistory(max_entries=max_history)

        # Validator
        self._validator = PlanValidator()

        # Worker thread
        self._worker_thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._running = False

        # Results queue for completed tasks
        self._results_queue: queue.Queue[Task] = queue.Queue()

    def start(self):
        """Start the worker thread."""
        if self._running:
            return

        self._stop_event.clear()
        self._running = True
        self._worker_thread = threading.Thread(
            target=self._worker_loop,
            daemon=True,
            name="TaskManagerWorker"
        )
        self._worker_thread.start()

    def stop(self):
        """Stop the worker thread."""
        if not self._running:
            return

        self._stop_event.set()
        # Put a sentinel to unblock the queue.get()
        self._task_queue.put(None)  # type: ignore

        if self._worker_thread:
            self._worker_thread.join(timeout=2.0)
            self._worker_thread = None

        self._running = False

    def submit_plan(self, plan: ExecutionPlan) -> bool:
        """
        Submit an execution plan for processing.

        Returns True if plan was accepted, False if invalid.
        """
        # Validate the plan
        is_valid, error = self._validator.validate_plan(plan.tasks)

        if not is_valid:
            print(f"[TaskManager] Plan validation failed: {error}")
            return False

        # Create tasks from plan and add to queue
        for task_data in plan.tasks:
            task = Task(
                skill=task_data.skill,
                action=task_data.action,
                args=task_data.args,
                priority=task_data.priority,
                depends_on=task_data.depends_on,
            )
            self._task_queue.put(task)

        return True

    def submit_task(self, task: Task) -> bool:
        """Submit a single task for execution."""
        error = self._validator.validate_task(task)
        if error:
            print(f"[TaskManager] Task validation failed: {error}")
            return False

        self._task_queue.put(task)
        return True

    def _worker_loop(self):
        """Worker thread main loop."""
        # Ensure executor is available
        if self.executor is None:
            from friday.core.skill_manager import SkillManager
            if self.skill_manager is None:
                self.skill_manager = SkillManager()
            self.executor = Executor(self.skill_manager)

        while not self._stop_event.is_set():
            try:
                # Get task with timeout to check stop event periodically
                task = self._task_queue.get(timeout=0.1)

                if task is None:  # Sentinel
                    break

                self._execute_task(task)

            except queue.Empty:
                continue
            except Exception as e:
                print(f"[TaskManager] Worker error: {e}")

    def _execute_task(self, task: Task):
        """Execute a single task and handle its state."""
        task.status = "running"
        task.started_at = time.time()

        try:
            # Execute the task
            result = self.executor.execute(
                ExecutionPlan(tasks=[task])
            )

            task.status = "done"
            task.completed_at = time.time()
            task.result = result

            # Add to history
            self._history.add_task(task)

            # Put result in results queue for caller to retrieve
            self._results_queue.put(task)

        except Exception as e:
            task.status = "failed"
            task.completed_at = time.time()
            task.error = str(e)

            self._history.add_task(task)
            self._results_queue.put(task)

    def execute_plan(self, plan: ExecutionPlan) -> Task | None:
        """
        Execute a plan synchronously (non-blocking alternative).

        Returns the last task result or None if plan invalid.
        """
        # Validate
        is_valid, error = self._validator.validate_plan(plan.tasks)
        if not is_valid:
            print(f"[TaskManager] Plan validation failed: {error}")
            return None

        last_task = None

        for task_data in plan.tasks:
            task = Task(
                skill=task_data.skill,
                action=task_data.action,
                args=task_data.args,
                priority=task_data.priority,
                depends_on=task_data.depends_on,
            )

            task.status = "running"
            task.started_at = time.time()

            try:
                result = self.executor.execute(
                    ExecutionPlan(tasks=[task])
                )
                task.status = "done"
                task.completed_at = time.time()
                task.result = result

            except Exception as e:
                task.status = "failed"
                task.completed_at = time.time()
                task.error = str(e)

            self._history.add_task(task)
            last_task = task

        return last_task

    def cancel_task(self, task_id: str) -> bool:
        """Attempt to cancel a pending task."""
        # Note: We can only cancel tasks that are still in the queue
        # (status is "queued" and not started yet)
        # This is a simple implementation - real cancellation would need
        # to track running tasks and interrupt them

        # For now, just mark it in history if it exists
        task = self._history.get_by_id(task_id)
        if task and task.status == "queued":
            task.status = "cancelled"
            self._history.add_task(task)
            return True

        return False

    def cancel_all(self) -> int:
        """Cancel all pending tasks in the queue.

        Returns the number of tasks cancelled.
        """
        cancelled_count = 0

        # Cancel tasks currently in the queue
        # We can't easily remove from a queue.Queue, so we mark them
        # by checking and re-queuing non-cancelled tasks
        remaining_tasks = []
        while not self._task_queue.empty():
            try:
                task = self._task_queue.get_nowait()
                if isinstance(task, Task) and task.status == "queued":
                    task.status = "cancelled"
                    self._history.add_task(task)
                    cancelled_count += 1
                else:
                    remaining_tasks.append(task)
            except queue.Empty:
                break

        # Put back any tasks that weren't cancelled
        for task in remaining_tasks:
            self._task_queue.put(task)

        return cancelled_count

    def get_task_status(self, task_id: str) -> Task | None:
        """Get the current status of a task by ID."""
        # Check history first
        task = self._history.get_by_id(task_id)
        if task:
            return task

        # Check active queue
        # (This is a simplified check - a production implementation
        # would need to track queued but not-yet-executed tasks)
        return None

    def get_results(self) -> list[Task]:
        """Get all completed results (non-blocking)."""
        results = []
        while True:
            try:
                task = self._results_queue.get_nowait()
                results.append(task)
            except queue.Empty:
                break
        return results

    def get_history(self, count: int = 10) -> list[Task]:
        """Get recent completed tasks."""
        return self._history.get_recent(count)

    def get_stats(self) -> dict[str, int]:
        """Get statistics about the task history."""
        history = self._history.get_history()

        stats = {
            "total": len(history),
            "completed": 0,
            "failed": 0,
            "cancelled": 0,
            "pending": 0,
        }

        for task in history:
            status = task.status
            # Map internal status to stats keys
            if status == "done":
                stats["completed"] += 1
            elif status in stats:
                stats[status] += 1

        # Count pending/queued in current queue
        temp_count = 0
        for _ in self._task_queue.queue:
            if isinstance(_, Task):
                temp_count += 1
        stats["pending"] = temp_count

        return stats