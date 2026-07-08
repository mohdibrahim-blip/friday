class MemoryController:

    def should_remember(self, text):

        text = text.lower().strip()

        keywords = [
            "remember",
            "my name",
            "my favourite",
            "my favorite",
            "i like",
            "i love",
            "i prefer",
            "my watch",
            "favorite",
            "favourite",
            "my goal",
            "my dream",
            "my exam",
            "my project",
            "i study",
            "i work",
            "my birthday"
        ]

        return any(keyword in text for keyword in keywords)
    