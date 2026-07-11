"""
planner/planner.py

FRIDAY Planner.

Current Version:
Produces an ExecutionPlan from a routed request.

Future Version:
Will use the LLM to decompose complex tasks.
"""

from friday.planner.models import Task, ExecutionPlan


class Planner:

    def plan(self, route: str, prompt: str) -> ExecutionPlan:

        plan = ExecutionPlan()

        plan.add(
            Task(
                skill=route,
                action="execute",
                args={
                    "prompt": prompt
                }
            )
        )

        return plan
    