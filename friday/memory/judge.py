from ollama import chat


class MemoryJudge:

    def should_remember(self, text):

        response = chat(
            model="qwen3:8b",
            messages=[
                {
                    "role": "system",
                    "content":
                    """
You decide whether a user's message should be stored as long-term memory.

Store things like:
- name
- age
- preferences
- likes
- dislikes
- goals
- projects
- exams
- important personal facts

Do NOT store:
- greetings
- jokes
- math questions
- temporary requests
- casual conversation

Reply ONLY with:

YES

or

NO
                    """
                },
                {
                    "role": "user",
                    "content": text
                }
            ]
        )

        return "YES" in response["message"]["content"].upper()
    