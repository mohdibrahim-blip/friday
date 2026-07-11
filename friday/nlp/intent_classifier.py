"""
nlp/intent_classifier.py

FRIDAY Intent Classifier.

Its only job is to determine which skill should
handle a user's request.

The Router should never interact with the LLM directly.
Instead it asks this classifier.

Current Version:
- Uses the Brain (Qwen) for intent classification.

Future Versions:
- Confidence scores
- Multi-intent detection
- Context-aware routing
"""

from friday.brain import Brain


class IntentClassifier:

    def __init__(self):

        self.brain = Brain()

    def classify(self, prompt: str, available_skills: list[str]) -> str:

        skill_list = "\n".join(f"- {skill}" for skill in available_skills)

        system_prompt = f"""
You are FRIDAY's Intent Classifier.

Available Skills:

{skill_list}

Rules:

- Choose EXACTLY ONE skill.
- Return ONLY the skill name.
- No explanation.
- No punctuation.
- If no skill matches, return:

brain

User Request:

{prompt}
"""

        response = self.brain.ask(
            [
                {
                    "role": "user",
                    "content": system_prompt
                }
            ]
        )

        return response.strip().lower()
    