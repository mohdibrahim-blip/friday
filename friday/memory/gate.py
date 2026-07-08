class MemoryGate:

    def should_analyze(self, text):

        text = text.lower().strip()

        # Ignore very short messages
        if len(text) < 10:
            return False

        # Ignore obvious commands/questions
        skip_starts = [
            "hi",
            "hello",
            "hey",
            "bye",
            "exit",
            "quit",
            "thanks",
            "thank you",
            "calculate",
            "what is",
            "who is",
            "when is",
            "where is",
            "tell me",
            "show me",
            "can you",
            "could you",
            "help me"
        ]

        for phrase in skip_starts:
            if text.startswith(phrase):
                return False

        return True
    