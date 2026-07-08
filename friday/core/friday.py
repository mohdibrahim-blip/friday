from friday.brain import Brain
from friday.memory import Conversation
from friday.memory import MemoryManager
from friday.core.router import Router

class Friday:

    def __init__(self):
        self.brain = Brain()
        self.memory = Conversation()
        self.memory_manager = MemoryManager()
        self.router = Router()

    def ask(self, prompt):
        route = self.router.route(prompt)
        self.memory.add_user(prompt)

        if route == "brain":
            answer = self.brain.ask(self.memory.get_messages())

        elif route == "calculator":
            # Native Calculator Skill: Solves math instantly in Python
            try:
                # Filter input down to safe mathematical characters only
                allowed_chars = "0123456789+-*/(). "
                clean_prompt = "".join([c for c in prompt if c in allowed_chars]).strip()
                
                if clean_prompt:
                    result = eval(clean_prompt)
                    answer = f"Sir, the result is {result}."
                else:
                    # If it's a word-based math problem (e.g., "add five and five"), let the brain solve it
                    answer = self.brain.ask(self.memory.get_messages())
            except Exception:
                # If something fails, seamlessly fall back to the brain
                answer = self.brain.ask(self.memory.get_messages())

        elif route in ["memory", "skill"]:
            # Temporary Fallback: Until Phase 1 & 2 are complete, 
            # route these to the brain so FRIDAY stays fully responsive.
            answer = self.brain.ask(self.memory.get_messages())

        else:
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