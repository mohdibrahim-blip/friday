from friday.brain import Brain
from friday.memory import Conversation
from friday.memory import MemoryManager
from friday.memory import MemoryController

class Friday:

    def __init__(self):

        self.brain = Brain()
        self.memory = Conversation()
        self.memory_manager = MemoryManager()
        self.memory_controller = MemoryController()

    def ask(self, prompt):

        self.memory.add_user(prompt)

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