from friday.config.config import MAX_HISTORY


class Conversation:

    def __init__(self):

        self.messages = []

    def _trim(self):
        """Keep only the last MAX_HISTORY messages."""
        if len(self.messages) > MAX_HISTORY:
            self.messages = self.messages[-MAX_HISTORY:]

    def add_user(self, text):

        self.messages.append(
            {
                "role": "user",
                "content": text
            }
        )
        self._trim()

    def add_assistant(self, text):

        self.messages.append(
            {
                "role": "assistant",
                "content": text
            }
        )
        self._trim()

    def get_messages(self):

        return self.messages
    