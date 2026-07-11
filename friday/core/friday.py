import datetime

from friday.brain import Brain

from friday.memory import Conversation
from friday.memory import MemoryManager
from friday.memory import MemoryAnalyzer
from friday.memory import MemoryGate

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

        self.router = Router()

        self.skill_manager = SkillManager()
        self.planner = Planner()
        self.executor = Executor(self.skill_manager)

        # Automatically load every skill
        loader = SkillLoader()

        for skill in loader.load():
            self.skill_manager.register(skill)

    def ask(self, prompt):

        self.memory.add_user(prompt)

        # -------------------------
        # Long-term Memory
        # -------------------------

        if self.memory_gate.should_analyze(prompt):

            analysis = self.memory_analyzer.analyze(prompt)

            if analysis["remember"]:
                self.memory_manager.remember(
                    analysis["facts"]
                )

        clean_prompt = prompt.lower().strip()

        # -------------------------
        # Fast Local Routing
        # -------------------------

        math_words = [
            "times",
            "multiplied",
            "divide",
            "divided",
            "plus",
            "minus",
            "add",
            "subtract",
        ]

        math_symbols = [
            "+",
            "-",
            "*",
            "/",
        ]

        has_digits = any(c.isdigit() for c in clean_prompt)

        is_math = (
            has_digits
            and (
                any(w in clean_prompt for w in math_words)
                or any(s in clean_prompt for s in math_symbols)
            )
        )

        live_time = [
            "what time",
            "current time",
            "time now",
            "what's the time",
            "tell me the time",
        ]

        live_date = [
            "what is the date",
            "today's date",
            "current date",
            "what day is it",
            "tell me the date",
        ]

        history_words = [
            "was",
            "were",
            "history",
            "born",
            "release",
            "won",
            "created",
            "built",
        ]

        historical = any(
            word in clean_prompt
            for word in history_words
        )

        if is_math:

            route = "calculator"

        elif any(x in clean_prompt for x in live_time) and not historical:

            route = "time_local"

        elif any(x in clean_prompt for x in live_date) and not historical:

            route = "date_local"

        else:

            route = self.router.route(prompt)

        # -------------------------
        # Execute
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

        else:

            execution_prompt = prompt

            # Calculator preprocessing
            if route == "calculator":

                execution_prompt = clean_prompt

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
    