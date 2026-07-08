import json
from friday.config.config import FACTS_FILE


class MemoryManager:

    def __init__(self):

        self.facts_file = FACTS_FILE

    def load_facts(self):

        with open(self.facts_file, "r") as file:

            return json.load(file)

    def save_facts(self, facts):

        with open(self.facts_file, "w") as file:

            json.dump(facts, file, indent=4)
            