import json
import time

from friday.brain.llm import LLM


class MemoryRetriever:

    def __init__(self):

        self.llm = LLM()

    def retrieve(self, prompt, facts):

        if not facts:
            return {}

        memory_text = "\n".join(
            f"{k}: {v}" for k, v in facts.items()
        )

        query = f"""
You are FRIDAY's memory retrieval system.

User's current request:
{prompt}

Known memories:
{memory_text}

Return ONLY the memories that are relevant to answering the user's request.

Reply ONLY with valid JSON.

Example:

{{
    "favorite_team": "Barcelona"
}}

If nothing is relevant:

{{}}
"""

        start = time.perf_counter()
        reply = self.llm.generate(
            [
                {
                    "role": "system",
                    "content": "Reply ONLY with valid JSON."
                },
                {
                    "role": "user",
                    "content": query
                }
            ],
            think=False  # Classification/JSON task - no thinking needed
        )
        elapsed = time.perf_counter() - start
        print(f"[TIMING] MemoryRetriever.retrieve took {elapsed:.3f}s")

        try:

            return json.loads(reply)

        except Exception:

            return {}
        