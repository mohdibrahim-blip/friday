import json

from friday.brain.llm import LLM


class MemoryAnalyzer:

    def __init__(self):

        self.llm = LLM()

    def analyze(self, text):

        prompt = f"""
Analyze the following user message.

If it contains important long-term information,
return JSON ONLY.

Format:

{{
    "remember": true,
    "facts": {{
        "key":"value"
    }}
}}

If nothing should be remembered:

{{
    "remember": false,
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

        except:

            return {
                "remember": False,
                "facts": {}
            }
        