"""Tests for the TaskManager module."""

import sys
import tempfile
import os

sys.path.insert(0, "C:/Users/mohdi/OneDrive/Desktop/Friday")

from friday.tasks.task import Task
from friday.tasks.task_history import TaskHistory
from friday.tasks.plan_validator import PlanValidator
from friday.tasks.task_manager import TaskManager
from friday.planner.models import ExecutionPlan


class MockExecutor:
    """Mock executor for testing."""
    def execute(self, plan):
        for task in plan:
            task.status = 'done'
            task.result = f'Executed {task.skill}.{task.action}'
        return 'mock result'


def test_task_serialization():
    """Test Task serialization and deserialization."""
    t = Task(skill='browser', action='open', args={'url': 'youtube'})
    assert t.status == "queued"

    d = t.to_dict()
    assert d['skill'] == 'browser'
    assert d['action'] == 'open'
    assert d['args']['url'] == 'youtube'

    t2 = Task.from_dict(d)
    assert t2.id == t.id
    assert t2.skill == t.skill
    assert t2.action == t.action
    assert t2.args == t.args

    print("test_task_serialization: PASSED")


def test_task_history():
    """Test TaskHistory with persistence."""
    with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
        temp_path = f.name

    try:
        h = TaskHistory(max_entries=3, history_file=temp_path)

        # Add 5 tasks, should only keep 3
        for i in range(5):
            h.add_task(Task(skill='browser', action='open', args={'url': f'test{i}.com'}, status='done'))

        assert h.count() == 3, f"Expected 3, got {h.count()}"

        # First task kept should be index 2 (oldest of the kept ones)
        recent = h.get_recent(2)
        assert len(recent) == 2

        # Test clear
        h.clear()
        assert h.count() == 0

        print("test_task_history: PASSED")
    finally:
        os.unlink(temp_path)


def test_plan_validator():
    """Test PlanValidator."""
    v = PlanValidator()

    # Valid browser.open
    assert v.validate_task(Task(skill='browser', action='open', args={'url': 'youtube'})) is None

    # Valid browser.search
    assert v.validate_task(Task(skill='browser', action='search', args={'query': 'cats'})) is None

    # Valid app.open
    assert v.validate_task(Task(skill='app', action='open', args={'app': 'notepad'})) is None

    # Invalid skill
    assert v.validate_task(Task(skill='evil', action='doit', args={})) is not None

    # Invalid action for browser
    assert v.validate_task(Task(skill='browser', action='format_disk', args={})) is not None

    # Missing required arg for browser.open
    assert v.validate_task(Task(skill='browser', action='open', args={})) is not None

    # Plan validation
    plan = ExecutionPlan()
    plan.add(Task(skill='browser', action='open', args={'url': 'google'}))
    plan.add(Task(skill='browser', action='search', args={'query': 'test'}))
    valid, err = v.validate_plan(plan.tasks)
    assert valid, f"Plan should be valid: {err}"

    # Plan with invalid task
    plan2 = ExecutionPlan()
    plan2.add(Task(skill='browser', action='open', args={'url': 'google'}))
    plan2.add(Task(skill='browser', action='evil', args={}))
    valid, err = v.validate_plan(plan2.tasks)
    assert not valid

    print("test_plan_validator: PASSED")


def test_task_manager():
    """Test TaskManager with mock executor."""
    tm = TaskManager(executor=MockExecutor(), skill_manager=None)
    tm.start()

    plan = ExecutionPlan()
    plan.add(Task(skill='browser', action='open', args={'url': 'youtube'}))
    plan.add(Task(skill='browser', action='search', args={'query': 'cats'}))

    accepted = tm.submit_plan(plan)
    assert accepted, "Plan should be accepted"

    import time
    time.sleep(0.3)

    stats = tm.get_stats()
    assert stats['total'] >= 2, f"Expected at least 2 tasks, got {stats['total']}"
    assert stats['completed'] >= 2, f"Expected at least 2 completed, got {stats['completed']}"

    history = tm.get_history(5)
    assert len(history) >= 2

    tm.stop()
    print("test_task_manager: PASSED")


def test_task_manager_rejects_invalid_plan():
    """Test that TaskManager rejects invalid plans."""
    tm = TaskManager(executor=MockExecutor(), skill_manager=None)

    plan = ExecutionPlan()
    plan.add(Task(skill='evil', action='doit', args={}))

    accepted = tm.submit_plan(plan)
    assert not accepted, "Invalid plan should be rejected"

    print("test_task_manager_rejects_invalid_plan: PASSED")


if __name__ == "__main__":
    test_task_serialization()
    test_task_history()
    test_plan_validator()
    test_task_manager()
    test_task_manager_rejects_invalid_plan()
    print("\n=== ALL TASKS MODULE TESTS PASSED ===")