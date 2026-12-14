import datetime
import time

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

        self.memory = Conversation()
        self.memory_manager = MemoryManager()
        self.memory_analyzer = MemoryAnalyzer()
        self.memory_gate = MemoryGate()

        self.brain = Brain(memory_manager=self.memory_manager)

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

    def ask(self, prompt, voice_mode=False):
        # Empty/whitespace input - early return, no LLM call
        if not prompt or not prompt.strip():
            return "Sir, I didn't catch that."

        start_total = time.perf_counter()
        self.memory.add_user(prompt)

        # -------------------------
        # Long-Term Memory
        # -------------------------
        start_analyze = time.perf_counter()
        if self.memory_gate.should_analyze(prompt):
            analysis = self.memory_analyzer.analyze(prompt)
            if analysis["remember"]:
                self.memory_manager.remember(analysis["facts"])
        analyze_time = time.perf_counter() - start_analyze
        print(f"[TIMING] Memory analysis took {analyze_time:.3f}s")

        # -------------------------
        # Routing
        # -------------------------
        start_route = time.perf_counter()
        route = self.router.route(prompt)
        route_time = time.perf_counter() - start_route
        print(f"[TIMING] Router.route took {route_time:.3f}s (route={route})")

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
            # Run retriever ONCE and cache for answer generation
            cached_facts = self.brain.memory_retriever.retrieve(
                prompt, self.brain.memory_manager.load_facts()
            )
            answer = self.brain.ask(self.memory.get_messages(), voice_mode=voice_mode, cached_facts=cached_facts)

        # -------------------------
        # Skill Execution
        # -------------------------
        else:
            answer = self.skill_manager.execute(route, prompt)

            if answer is None:
                # Run retriever ONCE and cache for answer generation
                cached_facts = self.brain.memory_retriever.retrieve(
                    prompt, self.brain.memory_manager.load_facts()
                )
                answer = self.brain.ask(self.memory.get_messages(), voice_mode=voice_mode, cached_facts=cached_facts)

        # Add assistant response to conversation history and return
        self.memory.add_assistant(answer)
        total_time = time.perf_counter() - start_total
        print(f"[TIMING] Friday.ask total took {total_time:.3f}s")
        return answer

    def remember(self, key, value):
        facts = self.memory_manager.load_facts()
        facts[key] = value
        self.memory_manager.save_facts(facts)

    def recall(self, key):
        facts = self.memory_manager.load_facts()
        return facts.get(key)
    