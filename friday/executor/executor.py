from friday.planner.models import ExecutionPlan


class Executor:

    def __init__(self, skill_manager):

        self.skill_manager = skill_manager

    def execute(self, plan: ExecutionPlan):

        last_result = None

        for task in plan:

            skill = self.skill_manager.get_skill(task.skill)

            if skill is None:

                print(f"Unknown skill: {task.skill}")

                continue

            last_result = skill.execute(

                {

                    "action": task.action,

                    "args": task.args

                }

            )

        return last_result