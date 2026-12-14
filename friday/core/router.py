"""
core/router.py

Fast deterministic routing first, then the AI Intent Classifier as a
fallback, then Brain as the last resort.
"""

import re

from friday.nlp import IntentClassifier


class Router:

    def __init__(self, skill_manager, brain):
        self.skill_manager = skill_manager
        self.classifier = IntentClassifier(brain)

    def route(self, prompt: str) -> str:

        prompt = prompt.lower().strip()
        words = set(re.findall(r"[a-zA-Z']+", prompt))
        if self._needs_planner(prompt):
         return "planner"

        # ---------- Fast deterministic routes ----------

        if self._is_calculator(prompt, words):
            return "calculator"

        if self._is_time(prompt, words):
            return "time_local"

        if self._is_date(prompt, words):
            return "date_local"

        # Currency MUST come before converter
        if self._is_currency(prompt, words):
            return "currency"

        if self._is_converter(prompt, words):
            return "converter"

        if self._is_browser(prompt, words):
            return "browser"

        # ---------- AI Intent Classifier ----------

        prediction = self.classifier.classify(
            prompt,
            self.skill_manager.list_skills(),
        ).strip().lower()

        if self.skill_manager.has_skill(prediction):
            return prediction

        return "brain"

    # ------------------------------------------------
    # Every check below matches against the tokenized `words` set for
    # single-word triggers, not raw substring containment. That's the
    # fix: short trigger words like "cad", "eur", "aud", "pound",
    # "gram", "foot", "mm", "add", "plus" were previously matching as
    # substrings of unrelated words - "decade" (cad), "neuron" (eur),
    # "audio"/"fraud" (aud), "compound"/"telegram"/"instagram"/
    # "grammar"/"program" (pound/gram), "football" (foot), "yummy"
    # (mm), "surplus" (plus), "address" (add).
    # ------------------------------------------------

    def _is_calculator(self, prompt, words):
        math_words = {
            "plus", "minus", "times", "multiplied",
            "divide", "divided", "add", "subtract",
        }
        if not any(ch.isdigit() for ch in prompt):
            return False
        return bool(words & math_words) or any(s in prompt for s in "+-*/")

    def _is_time(self, prompt, words):
        queries = (
            "what time", "current time", "time now",
            "what's the time", "tell me the time",
        )
        return any(q in prompt for q in queries) or "clock" in words

    def _is_date(self, prompt, words):
        queries = (
            "what is the date", "today's date", "current date",
            "what day is it", "tell me the date",
            "what is today", "what's today", "whats today",
            "date today", "today date",
        )
        return any(q in prompt for q in queries)

    def _is_currency(self, prompt, words):
        currency_words = {
            "usd", "eur", "gbp", "jpy", "inr",
            "aud", "cad", "chf", "cny",
            "dollar", "dollars",
            "rupee", "rupees",
            "euro", "euros",
            "pound", "pounds",
            "yen",
            "currency",
        }
        return bool(words & currency_words) or "exchange rate" in prompt

    def _is_converter(self, prompt, words):
        # Never treat currency conversions as generic conversions
        if self._is_currency(prompt, words):
            return False

        units = {
            "km", "kilometer", "kilometers",
            "mile", "miles",
            "meter", "meters",
            "cm", "mm",
            "inch", "inches",
            "foot", "feet",
            "kg", "kilogram", "kilograms",
            "gram", "grams",
            "lb", "lbs",
            "ounce", "ounces",
            "liter", "litre", "liters", "litres",
            "gallon", "gallons",
            "celsius", "fahrenheit",
            "kelvin",
        }
        return "convert" in prompt or bool(words & units)

    def _is_browser(self, prompt, words):
        # "search" is deliberately NOT included here - it's ambiguous
        # with the planned File Search skill ("search for my resume.pdf"
        # vs "search for cats"), and that's a distinction the AI
        # classifier can make from context far better than a keyword
        # check can. Also deliberately NOT matching bare "open X" -
        # "open chrome" vs "open reddit.com" needs the same judgment
        # call as "app" vs "browser", which is exactly what the
        # classifier is for.
        if prompt.startswith(("click ", "type ")):
            return True

        # Stop phrases that should NEVER trigger browser
        stop_phrases = {
            "go to sleep", "goes to sleep", "go back to sleep",
            "stop listening", "that's all", "goodnight",
        }
        if prompt in stop_phrases:
            return False

        # "go to " must be at the START of the prompt, followed by a site/URL
        if prompt.startswith("go to "):
            target = prompt[6:].strip()  # after "go to "
            if not target:
                return False
            # Must be a URL (contains dot) or a known site
            known_sites = {
                "youtube", "google", "github", "reddit", "gmail",
                "wikipedia", "twitter", "x.com", "facebook",
                "linkedin", "stackoverflow", "stackoverflow.com",
            }
            # Check if target is a known site or looks like a URL
            first_token = target.split()[0] if target.split() else ""
            return "." in first_token or first_token in known_sites

        return any(
            p in prompt for p in
            ("navigate to ", "open browser", "close browser",
             "scroll up", "scroll down")
        )
    def _needs_planner(self, prompt: str) -> bool:

        prompt = prompt.lower()

        connectors = (
        " and ",
        " then ",
        " after ",
        " before ",
        " followed by ",
        " next ",)

        return any(c in prompt for c in connectors)
    