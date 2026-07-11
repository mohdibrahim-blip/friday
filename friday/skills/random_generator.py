"""
skills/random_generator.py

Interprets random-generation requests (numbers in a range, dice rolls,
coin flips) and handles them entirely locally via Python's stdlib
random module - no Service layer needed, same as Calculator/Time/Date.

Built against the BaseSkill pattern shown in your handoff doc's
WeatherSkill example - I haven't seen skills/base.py directly. If this
doesn't instantiate cleanly (e.g. a "can't instantiate abstract class"
error naming a missing member), paste base.py and I'll match it exactly.

Kept as random_generator.py rather than random.py so it can never shadow
the stdlib random module, given this project's import-path history.
"""

from __future__ import annotations

import random
import re

from .base import BaseSkill

_RANGE_PATTERN = re.compile(
    r"^(?:random\s+number|pick\s+a\s+number|give\s+me\s+a\s+number)"
    r"\s*(?:between|from)?\s*(\d+)\s*(?:and|to|-)\s*(\d+)\s*[\.\?!]?$",
    re.IGNORECASE,
)
_PLAIN_NUMBER_PATTERN = re.compile(
    r"^(?:random\s+number|pick\s+a\s+number|give\s+me\s+a\s+number)\s*[\.\?!]?$",
    re.IGNORECASE,
)
_DICE_PATTERN = re.compile(r"^roll\s+(?:a\s+)?di(?:c)?e\s*[\.\?!]?$", re.IGNORECASE)
_COIN_PATTERN = re.compile(r"^(?:flip\s+(?:a\s+)?coin|coin\s+flip)\s*[\.\?!]?$", re.IGNORECASE)

DEFAULT_MIN, DEFAULT_MAX = 1, 100


class RandomSkill(BaseSkill):

    @property
    def name(self):
        return "random"

    def execute(self, prompt):
        text = prompt.strip()

        if _DICE_PATTERN.match(text):
            return f"You rolled a {random.randint(1, 6)}."

        if _COIN_PATTERN.match(text):
            return f"It's {random.choice(['heads', 'tails'])}."

        match = _RANGE_PATTERN.match(text)
        if match:
            low, high = int(match.group(1)), int(match.group(2))
            if low > high:
                low, high = high, low
            return f"Your random number is {random.randint(low, high)}."

        if _PLAIN_NUMBER_PATTERN.match(text):
            return f"Your random number is {random.randint(DEFAULT_MIN, DEFAULT_MAX)}."

        return ("Try 'random number', 'random number between 1 and 50', "
                "'roll a dice', or 'flip a coin'.")
    