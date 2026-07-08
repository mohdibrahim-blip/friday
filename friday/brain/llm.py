from ollama import chat
from friday.config.config import MODEL_NAME


class LLM:

    def __init__(self, model=MODEL_NAME):

        self.model = model

    def generate(self, messages):

        response = chat(
            model=self.model,
            messages=messages
        )

        return response["message"]["content"]