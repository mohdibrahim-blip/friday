from friday.brain import Brain
from friday.memory import Conversation
from friday.memory import MemoryManager
from friday.memory import MemoryAnalyzer
from friday.core.router import Router


class Friday:

    def __init__(self):

        self.brain = Brain()
        self.memory = Conversation()
        self.memory_manager = MemoryManager()
        self.memory_analyzer = MemoryAnalyzer()
        self.router = Router()

    def ask(self, prompt):

        route = self.router.route(prompt)

        self.memory.add_user(prompt)

        analysis = self.memory_analyzer.analyze(prompt)

        if analysis["remember"]:

         self.memory_manager.remember(analysis["facts"])

        if route == "brain":

            answer = self.brain.ask(self.memory.get_messages())

        elif route == "calculator":

            try:

                allowed_chars = "0123456789+-*/(). "

                clean_prompt = "".join(
                    [c for c in prompt if c in allowed_chars]
                ).strip()

                if clean_prompt:

                    result = eval(clean_prompt)

                    answer = f"Sir, the result is {result}."

                else:

                    answer = self.brain.ask(self.memory.get_messages())

            except Exception:

                answer = self.brain.ask(self.memory.get_messages())

        elif route in ["memory", "skill"]:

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
    