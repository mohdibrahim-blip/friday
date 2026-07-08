import json
from pathlib import Path


class MemoryManager:

    def __init__(self):

        self.data_path = Path("friday") / "data"

        self.facts_file = self.data_path / "facts.json"

    def load_facts(self):

        with open(self.facts_file, "r") as file:

            return json.load(file)

    def save_facts(self, facts):

        with open(self.facts_file, "w") as file:

            json.dump(facts, file, indent=4)