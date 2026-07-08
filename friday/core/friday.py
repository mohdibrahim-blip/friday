import datetime
from friday.brain import Brain
from friday.memory import Conversation
from friday.memory import MemoryManager
from friday.memory import MemoryAnalyzer
from friday.memory import MemoryGate
from friday.core.router import Router
from friday.core.skill_manager import SkillManager
from friday.skills import (
    CalculatorSkill,
    TimeSkill,
    DateSkill,
    ConverterSkill
)

class Friday:

    def __init__(self):
        self.brain = Brain()

        self.memory = Conversation()
        self.memory_manager = MemoryManager()
        self.memory_analyzer = MemoryAnalyzer()
        self.memory_gate = MemoryGate()

        self.router = Router()
        self.skill_manager = SkillManager()

        # Register Skills
        self.skill_manager.register(
            "calculator",
            CalculatorSkill()
        )
        self.skill_manager.register(
            "time",
            TimeSkill()
        )
        self.skill_manager.register(
            "date",
            DateSkill()
        )
        self.skill_manager.register(
            "converter",
            ConverterSkill()
        )

    def ask(self, prompt):
        route = self.router.route(prompt)
        self.memory.add_user(prompt)

        # Analyze long-term memory only when needed
        if self.memory_gate.should_analyze(prompt):
            analysis = self.memory_analyzer.analyze(prompt)
            if analysis["remember"]:
                self.memory_manager.remember(
                    analysis["facts"]
                )

        # Clean up input for strict fallback phrases
        clean_prompt = prompt.lower().strip()

        # Specific phrases that mean the user wants the literal PRESENT clock/calendar
        live_time_phrases = ["what time", "current time", "time now", "time is it", "what's the time", "tell me the time"]
        live_date_phrases = ["what is the date", "today's date", "current date", "what's the date", "what day is it", "tell me the date"]
        
        # Keywords that mean the question is historical/past-tense
        past_keywords = ["was", "were", "history", "born", "happen", "release", "last time", "did", "won", "built", "create", "started"]

        # Is this a historical question?
        is_historical = any(pk in clean_prompt for pk in past_keywords)

        # 1. LIVE TIME INTERCEPTOR (Only fires if it's NOT a historical question)
        if (route == "time" or any(kw in clean_prompt for kw in live_time_phrases)) and not is_historical:
            answer = f"Sir, the current time is {datetime.datetime.now().strftime('%I:%M %p')}."

        # 2. LIVE DATE INTERCEPTOR (Only fires if it's NOT a historical question)
        elif (route == "date" or any(kw in clean_prompt for kw in live_date_phrases)) and not is_historical:
            answer = f"Sir, today's date is {datetime.datetime.now().strftime('%A, %B %d, %Y')}."

        # 3. CORE BRAIN & GENERIC ROUTES
        elif route in ["brain", "memory", "skill"]:
            answer = self.brain.ask(self.memory.get_messages())

        # 4. OTHER REGISTERED SKILLS (Calculator, Converter, or fallback historical skills)
        else:
            answer = self.skill_manager.execute(
                route,
                prompt
            )

            # Fallback to LLM if skill fails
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
    