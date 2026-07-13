from friday.personality import SYSTEM_PROMPT


PLANNER_PROMPT = """
You are FRIDAY's planning engine.

Your ONLY job is to convert the user's request
into executable tasks.

Do not chat.

Do not explain.

Return structured steps.

Think carefully.

If the user asks for multiple actions,
break them into multiple tasks.

If the user misspells words,
infer the intended meaning.

If the request is ambiguous,
make the most reasonable assumption.
"""


class PromptBuilder:

    def build_chat(self, conversation, facts):

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]

        if facts:

            fact_text = "Known facts about the user:\n"

            for key, value in facts.items():
                fact_text += f"- {key}: {value}\n"

            messages.append(
                {
                    "role": "system",
                    "content": fact_text
                }
            )

        messages.extend(conversation)

        return messages

    def build_plan(self, conversation, facts):

        messages = [
            {
                "role": "system",
                "content": PLANNER_PROMPT
            }
        ]

        if facts:

            fact_text = "Known facts about the user:\n"

            for key, value in facts.items():
                fact_text += f"- {key}: {value}\n"

            messages.append(
                {
                    "role": "system",
                    "content": fact_text
                }
            )

        messages.extend(conversation)

        return messages
    