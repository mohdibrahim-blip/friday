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
    ConverterSkill,
    WeatherSkill,
    AppLauncherSkill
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
        self.skill_manager.register("calculator", CalculatorSkill())
        self.skill_manager.register("time", TimeSkill())
        self.skill_manager.register("date", DateSkill())
        self.skill_manager.register("converter", ConverterSkill())
        self.skill_manager.register("weather", WeatherSkill())
        self.skill_manager.register("app", AppLauncherSkill())
        

    def ask(self, prompt):
        self.memory.add_user(prompt)

        # Analyze long-term memory only when needed
        if self.memory_gate.should_analyze(prompt):
            analysis = self.memory_analyzer.analyze(prompt)
            if analysis["remember"]:
                self.memory_manager.remember(analysis["facts"])

        # Clean up input for local rule parsing
        clean_prompt = prompt.lower().strip()

        # ------------------------------------------------------------------
        # 1. LOCAL GUARD RAILS (Bypasses LLM Router to save 100% VRAM)
        # ------------------------------------------------------------------
        
        # Math detection structural markers
        math_words = ["times", "multiplied", "divided", "divide", "plus", "minus", "add", "subtract"]
        math_symbols = ["+", "-", "*", "/"]
        has_digits = any(char.isdigit() for char in clean_prompt)
        is_math_query = has_digits and (any(w in clean_prompt for w in math_words) or any(s in clean_prompt for s in math_symbols))

        # Clock / Calendar structural markers
        live_time_phrases = ["what time", "current time", "time now", "time is it", "what's the time", "tell me the time"]
        live_date_phrases = ["what is the date", "today's date", "current date", "what's the date", "what day is it", "tell me the date"]
        past_keywords = ["was", "were", "history", "born", "happen", "release", "last time", "did", "won", "built", "create", "started"]
        
        is_historical = any(pk in clean_prompt for pk in past_keywords)

        # Force routes locally before invoking the main router
        if is_math_query:
            route = "calculator"
        elif any(kw in clean_prompt for kw in live_time_phrases) and not is_historical:
            route = "time_local"
        elif any(kw in clean_prompt for kw in live_date_phrases) and not is_historical:
            route = "date_local"
        else:
            # Fall back to standard router only for complex language mapping
            route = self.router.route(prompt)

        # ------------------------------------------------------------------
        # 2. ROUTE EXECUTION MATRIX
        # ------------------------------------------------------------------
        
        # Local Time Direct Return
        if route == "time_local" or (route == "time" and not is_historical):
            answer = f"Sir, the current time is {datetime.datetime.now().strftime('%I:%M %p')}."

        # Local Date Direct Return
        elif route == "date_local" or (route == "date" and not is_historical):
            answer = f"Sir, today's date is {datetime.datetime.now().strftime('%A, %B %d, %Y')}."

        # Calculator Routing with built-in text-to-symbol conversion layer
        elif route == "calculator":
            # Translate verbal math operations into syntax standard computers read
            expr = clean_prompt
            expr = expr.replace("times", "*").replace("multiplied by", "*").replace("multiplied", "*")
            expr = expr.replace("divided by", "/").replace("divide by", "/").replace("divide", "/")
            expr = expr.replace("plus", "+").replace("add", "+")
            expr = expr.replace("minus", "-").replace("subtract", "-")
            
            # Send the optimized math expression directly to the calculator skill execution file
            answer = self.skill_manager.execute("calculator", expr)
            
            # Safety fallback loop
            if answer is None:
                answer = self.brain.ask(self.memory.get_messages())

        # Core Conversational Interceptor (Skips math/time fallbacks completely)
        elif route in ["brain", "memory", "skill"]:
            answer = self.brain.ask(self.memory.get_messages())

        # Generic Skill Manager Blocks (Converter, etc.)
        else:
            answer = self.skill_manager.execute(route, prompt)

            # System-wide LLM fallback backup
            if answer is None:
                answer = self.brain.ask(self.memory.get_messages())

        self.memory.add_assistant(answer)
        return answer

    def remember(self, key, value):
        facts = self.memory_manager.load_facts()
        facts[key] = value
        self.memory_manager.save_facts(facts)

    def recall(self, key):
        facts = self.memory_manager.load_facts()
        return facts.get(key)
    
    