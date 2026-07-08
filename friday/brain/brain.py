from friday.brain.llm import LLM
from friday.brain.prompt_builder import PromptBuilder

from friday.memory import MemoryManager
from friday.memory import MemoryRetriever


class Brain:

    def __init__(self):

        self.llm = LLM()

        self.prompt_builder = PromptBuilder()

        self.memory_manager = MemoryManager()

        self.memory_retriever = MemoryRetriever()

    def ask(self, conversation):

        facts = self.memory_manager.load_facts()

        current_prompt = conversation[-1]["content"]

        relevant_facts = self.memory_retriever.retrieve(
            current_prompt,
            facts
        )

        messages = self.prompt_builder.build(
            conversation,
            relevant_facts
        )

        return self.llm.generate(messages)
    