from friday.planner.parser import PlanParser


class Planner:

    def __init__(self, brain):

        self.brain = brain
        self.parser = PlanParser()

    def plan(self, prompt):

        raw_plan = self.brain.plan(prompt)

        return self.parser.parse(raw_plan)
    