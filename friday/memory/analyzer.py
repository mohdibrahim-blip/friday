import json

from friday.brain.llm import LLM


class MemoryAnalyzer:

    def __init__(self):
        self.llm = LLM()

    def analyze(self, text):

        prompt = f"""
You are FRIDAY's memory system.

Your job is to determine whether the user's message contains useful LONG-TERM information.

Remember things like:
- Name
- Age
- Favorite things
- Goals
- Education
- Occupation
- Skills
- Hobbies
- Projects
- Preferences
- Relationships

Ignore:
- Greetings
- Temporary emotions
- Today's meals
- Weather
- Small talk
- One-time events

Return ONLY valid JSON.

If memory should be stored:

{{
    "remember": true,
    "confidence": 0.95,
    "facts": {{
        "key": "value"
    }}
}}

Otherwise:

{{
    "remember": false,
    "confidence": 0.0,
    "facts": {{}}
}}

User:
{text}
"""

        reply = self.llm.generate(
            [
                {
                    "role": "system",
                    "content": "Reply ONLY with valid JSON."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        try:
            return json.loads(reply)

        except Exception:
            return {
                "remember": False,
                "confidence": 0.0,
                "facts": {}
            }
        