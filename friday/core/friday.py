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
        # Router now receives the same Brain instance Friday already
        # built, instead of IntentClassifier constructing its own
        # separate one internally.
        self.router = Router(self.skill_manager, self.brain)
        self.planner = Planner(self.brain)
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
        elif route == "planner":

         plan = self.planner.plan(prompt)

         answer = self.executor.execute(plan)
        elif route == "brain":
            answer = self.brain.ask(
                self.memory.get_messages()
            )

        # -------------------------
        # Skill Execution
        # -------------------------
       
            # Calculator's word-to-symbol conversion ("plus" -> "+")
            # now lives inside CalculatorSkill itself, not here -
            # friday.py stays a pure orchestrator, per your own rule
            # that business logic shouldn't live in this file.
        else:

          answer = self.skill_manager.execute(route, prompt)

          if answer is None:

           answer = self.brain.ask(
            self.memory.get_messages()
         )

    def remember(self, key, value):
        facts = self.memory_manager.load_facts()
        facts[key] = value
        self.memory_manager.save_facts(facts)

    def recall(self, key):
        facts = self.memory_manager.load_facts()
        return facts.get(key)
    