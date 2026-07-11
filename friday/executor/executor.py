"""
executor/executor.py

FRIDAY Executor.

Receives an ExecutionPlan and executes every task
through the SkillManager.

The Executor never performs work itself.
It simply dispatches tasks to the appropriate skill.
"""

from friday.planner.models import ExecutionPlan


class Executor:

    def __init__(self, skill_manager):

        self.skill_manager = skill_manager

    def execute(self, plan: ExecutionPlan):

        results = []

        for task in plan:

            result = self.skill_manager.execute(

                task.skill,

                task.args.get("prompt", "")

            )

            results.append(result)

        # Current version:
        # return first result (single-task plans)

        if not results:

            return None

        return results[0]
    