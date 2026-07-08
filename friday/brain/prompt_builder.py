from friday.personality import SYSTEM_PROMPT


class PromptBuilder:

    def build(self, conversation, facts):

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