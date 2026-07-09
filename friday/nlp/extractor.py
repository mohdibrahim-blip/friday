import re


class EntityExtractor:

    def extract_location(self, text):

        text = text.lower()

        patterns = [

            r"weather in (.+)",
            r"temperature in (.+)",
            r"forecast for (.+)",
            r"forecast in (.+)",
            r"rain in (.+)",
            r"snow in (.+)",
            r"humidity in (.+)",
            r"wind in (.+)",

            r"in (.+)"
        ]

        for pattern in patterns:

            match = re.search(pattern, text)

            if match:

                location = match.group(1).strip()

                location = re.sub(
                    r"\b(today|tomorrow|right now|now)\b",
                    "",
                    location
                )

                return location.strip()

        return None
    def extract_app(self, text):

     words = text.lower().split()

     trigger_words = {

        "open",
        "launch",
        "start",
        "run"
      }

     for i, word in enumerate(words):

        if word in trigger_words:

            return " ".join(words[i + 1:]).strip()

     return None