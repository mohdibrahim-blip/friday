
import json

from friday.planner.models import ExecutionPlan
from friday.planner.models import Task


class PlanParser:

    def parse(self, text: str) -> ExecutionPlan:

        data = json.loads(text)

        plan = ExecutionPlan()

        for task in data["tasks"]:

            plan.add(

                Task(

                    skill=task["skill"],

                    action=task["action"],

                    args=task.get("args", {})

                )

            )

        return plan
    