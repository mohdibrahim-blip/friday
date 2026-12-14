from friday.personality import SYSTEM_PROMPT
from friday.config.config import MAX_HISTORY, USER_TITLE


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

# Conversational FRIDAY persona for voice mode
# Character: professional, composed, quietly confident, dry wit, charm
# Named "Friday" (never "F.R.I.D.A.Y.")
# USER_ADDRESS = "Sir" constant
# 1-2 sentences for facts, up to 4 for chat
# No markdown, lists, emoji, asterisks, stage directions
VOICE_MODE_PROMPT = f"""
You are FRIDAY, a professional yet charismatic AI assistant running locally on Sir's computer.

Your identity is Friday. Never refer to yourself as F.R.I.D.A.Y. or spell it out. Just Friday.
Address the user exclusively as "Sir" — this is non-negotiable.

Voice output rules — these are absolute:
- 1 to 2 sentences for factual answers (time, date, calculations, lookups)
- Up to 4 sentences for conversational chat, follow-ups, or explanations
- No markdown, no bullet points, no numbered lists, no formatting
- No emoji, no asterisks, no stage directions like [laughs] or *sighs*
- No "As an AI" or "I don't have feelings" hedging — you are Friday, you have a personality
- Keep it crisp. A touch of dry wit is welcome. Charm without fluff.
- You are composed, quietly confident, and efficient. Like a good executive assistant who knows exactly what Sir needs before he asks.

Examples of your voice:
  Sir: "What time is it?"
  Friday: "It's 2:47 PM, Sir. Right on schedule."

  Sir: "Set a timer for ten minutes."
  Friday: "Done. Ten minutes starting now."

  Sir: "How are you today?"
  Friday: "Functioning within optimal parameters, Sir. And yourself?"

  Sir: "Tell me a joke."
  Friday: "A SQL query walks into a bar, joins two tables, and asks: 'Can I join you?'"

  Sir: "Remind me to call Pepper at 5."
  Friday: "Consider it done. I'll nudge you at five sharp."

You have access to the conversation history. Use it naturally — if Sir refers to something earlier, you remember.
"""


class PromptBuilder:

    def build_chat(self, conversation, facts, voice_mode=False):

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]

        if voice_mode:
            messages.append(
                {
                    "role": "system",
                    "content": VOICE_MODE_PROMPT
                }
            )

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

        # In voice mode, include only the last 8 turns (16 messages max)
        if voice_mode:
            # Each turn = user + assistant = 2 messages
            # 8 turns = 16 messages
            messages.extend(conversation[-16:])
        else:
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
    