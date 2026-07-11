import datetime

from friday.brain import Brain

from friday.memory import (
    Conversation,
    MemoryManager,
    MemoryAnalyzer,
    MemoryGate,
)

from friday.core.router import Router
from friday.core.skill_manager import SkillManager
from friday.core.skill_loader import SkillLoader

from friday.planner import Planner
from friday.executor import Executor


class Friday:

    def __init__(self):

        self.brain = Brain()

        self.memory = Conversation()
        self.memory_manager = MemoryManager()
        self.memory_analyzer = MemoryAnalyzer()
        self.memory_gate = MemoryGate()

        self.skill_manager = SkillManager()

        self.router = Router(self.skill_manager)

        self.planner = Planner()
        self.executor = Executor(self.skill_manager)

        # Automatically load every skill
        loader = SkillLoader()

        for skill in loader.load():
            self.skill_manager.register(skill)

    def ask(self, prompt):

        self.memory.add_user(prompt)

        # -------------------------
        # Long-Term Memory
        # -------------------------

        if self.memory_gate.should_analyze(prompt):

            analysis = self.memory_analyzer.analyze(prompt)

            if analysis["remember"]:

                self.memory_manager.remember(
                    analysis["facts"]
                )

        # -------------------------
        # Routing
        # -------------------------

        route = self.router.route(prompt)

        # -------------------------
        # Local Responses
        # -------------------------

        if route == "time_local":

            answer = (
                f"Sir, the current time is "
                f"{datetime.datetime.now().strftime('%I:%M %p')}."
            )

        elif route == "date_local":

            answer = (
                f"Sir, today's date is "
                f"{datetime.datetime.now().strftime('%A, %B %d, %Y')}."
            )

        # -------------------------
        # Brain Fallback
        # -------------------------

        elif route == "brain":

            answer = self.brain.ask(
                self.memory.get_messages()
            )

        # -------------------------
        # Skill Execution
        # -------------------------

        else:

            execution_prompt = prompt

            # Temporary calculator preprocessing
            # (Later this moves into CalculatorSkill)
            if route == "calculator":

                execution_prompt = prompt.lower()

                execution_prompt = execution_prompt.replace(
                    "multiplied by", "*"
                )

                execution_prompt = execution_prompt.replace(
                    "multiplied", "*"
                )

                execution_prompt = execution_prompt.replace(
                    "times", "*"
                )

                execution_prompt = execution_prompt.replace(
                    "divided by", "/"
                )

                execution_prompt = execution_prompt.replace(
                    "divide by", "/"
                )

                execution_prompt = execution_prompt.replace(
                    "divide", "/"
                )

                execution_prompt = execution_prompt.replace(
                    "plus", "+"
                )

                execution_prompt = execution_prompt.replace(
                    "minus", "-"
                )

                execution_prompt = execution_prompt.replace(
                    "add", "+"
                )

                execution_prompt = execution_prompt.replace(
                    "subtract", "-"
                )

            plan = self.planner.plan(
                route,
                execution_prompt
            )

            answer = self.executor.execute(plan)

            if answer is None:

                answer = self.brain.ask(
                    self.memory.get_messages()
                )

        self.memory.add_assistant(answer)

        return answer

    def remember(self, key, value):

        facts = self.memory_manager.load_facts()

        facts[key] = value

        self.memory_manager.save_facts(facts)

    def recall(self, key):

        facts = self.memory_manager.load_facts()

        return facts.get(key)
    