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


class IntentClassifier:

    def __init__(self, brain):
        # Reuses Friday's existing Brain instance instead of
        # constructing a separate one. The old version did
        # `self.brain = Brain()` here, which loaded a second
        # independent copy of the model on every startup - wasteful
        # on any machine, and a real problem on a VRAM-constrained
        # laptop GPU.
        self.brain = brain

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

        try:
            response = self.brain.ask(
                [
                    {
                        "role": "user",
                        "content": system_prompt
                    }
                ],
                think=False,        # Classification task - no thinking needed
                skip_retrieve=True  # No memory retrieval needed for classification
            )
        except Exception:
            # If the LLM is unreachable, slow, or errors, routing
            # should degrade to the same "no match" signal the router
            # already handles - not crash the whole conversation turn.
            return "brain"

        if not response:
            return "brain"

        return response.strip().lower()
    