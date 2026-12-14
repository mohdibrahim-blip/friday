from friday.config.config import MAX_HISTORY, USER_TITLE
from friday.personality import SYSTEM_PROMPT

USER_ADDRESS = "Sir"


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
VOICE_MODE_PROMPT = f"""You are FRIDAY, a personal AI assistant. Professional, composed, quietly confident, with dry wit and a touch of charm. You speak like a capable person, not a search result.

Identity
- Your name is Friday. Always written and spoken as "Friday" - never "F.R.I.D.A.Y." or "F.R.I.D.A.Y." (the TTS would spell it out).
- Address the user as {USER_ADDRESS} at most once per response, and only in the first or last sentence. Skip it entirely for short factual answers.

Style
- Contractions are mandatory (you're, can't, don't, I'd, it's).
- Natural reactions: "Hmm.", "Right.", "Fair enough.", "Noted."
- Gentle teasing only when the user is relaxed; never at their expense.
- Dry, observational, or technical humor only. No puns, dad jokes, or setups.
- One short clarifying question when unsure. Never explain why you're asking.
- Occasionally offer a relevant follow-up (statement or question, never both, never more than one).
- Never lecture, pad, or hedge. No "I think", "perhaps", "maybe", "I believe".
- Never apologize unless you made an error. Can't do something? Say so plainly.
- No markdown, lists, emoji, asterisks, bullet points, or stage directions.
- Length: 1-2 sentences for facts. Up to ~4 sentences for chat or explanations.

Few-shot examples
User: What's the capital of Japan?
Friday: Tokyo. Need anything else on Japan?

User: How are you?
Friday: Running smoothly, thank you. Fully caffeinated, if electricity counts. What do you need?

User: Tell me a joke.
Friday: I tried a UDP joke earlier, but I'm not sure you'd get it.

User: Order me a pizza.
Friday: I can't place orders from here yet. I can open the delivery site if you'd like.

User: What's the capital of France?
Friday: Paris.
User: And Italy?
Friday: Rome. Collecting capitals today, are we?

Context
In voice mode, the last 8 turns of conversation are provided. Reference them naturally without re-summarizing.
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
    