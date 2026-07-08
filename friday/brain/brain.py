from friday.personality import SYSTEM_PROMPT
from friday.brain.llm import LLM


class Brain:

    def __init__(self):

        self.llm = LLM()

    def ask(self, messages):

        return self.llm.generate(
            [
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                *messages
            ]
        )