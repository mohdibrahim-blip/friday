import datetime
import time
import os
import re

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
from friday.tasks import TaskManager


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
        self.task_manager = TaskManager(executor=self.executor, skill_manager=self.skill_manager)
        self.task_manager.start()

        # Automatically load every skill
        loader = SkillLoader()
        for skill in loader.load():
            # Inject brain into WebSkill for summarization
            if hasattr(skill, 'name') and skill.name == "web":
                from friday.services.web_search_service import WebSearchService
                skill.__init__(self.brain, WebSearchService())
            self.skill_manager.register(skill)

        # Web request log file
        self._web_log_path = os.path.join(os.path.dirname(__file__), "..", "..", "web_requests.log")

    def _log_web_request(self, query: str):
        """Log outbound web request (query only) to local file."""
        try:
            with open(self._web_log_path, "a", encoding="utf-8") as f:
                timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                f.write(f"[{timestamp}] {query}\n")
        except Exception:
            pass  # Never fail the main flow for logging

    def ask(self, prompt, voice_mode=False):
        # Empty/whitespace input - early return, no LLM call
        if not prompt or not prompt.strip():
            return "Sir, I didn't catch that."

        # Handle offline/online voice commands
        prompt_lower = prompt.lower().strip()
        if prompt_lower in ("go offline", "go off line"):
            self.router.set_web_enabled(False)
            return "Sir, web lookup disabled. I'm offline."
        if prompt_lower in ("go online",):
            self.router.set_web_enabled(True)
            return "Sir, web lookup enabled. I'm online."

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

        # Log web requests
        if route == "web":
            self._log_web_request(prompt)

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
            answer = self.task_manager.execute_plan(plan)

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

        # Cap voice-mode answers at ~4 sentences
        if voice_mode:
            answer = self._cap_sentences(answer, max_sentences=4)

        # Add assistant response to conversation history and return
        self.memory.add_assistant(answer)
        total_time = time.perf_counter() - start_total
        print(f"[TIMING] Friday.ask total took {total_time:.3f}s")
        return answer

    def _cap_sentences(self, text: str, max_sentences: int = 4) -> str:
        """Truncate text at sentence boundary to max_sentences."""
        if not text:
            return text
        # Split on sentence boundaries (., !, ? followed by space or end)
        sentences = re.split(r'(?<=[.!?])\s+', text.strip())
        if len(sentences) <= max_sentences:
            return text
        return " ".join(sentences[:max_sentences])

    def remember(self, key, value):
        facts = self.memory_manager.load_facts()
        facts[key] = value
        self.memory_manager.save_facts(facts)

    def recall(self, key):
        facts = self.memory_manager.load_facts()
        return facts.get(key)