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
        self.web_enabled = True  # Offline mode toggle

    def route(self, prompt: str) -> str:

        prompt = prompt.lower().strip()
        words = set(re.findall(r"[a-zA-Z']+", prompt))

        # ---------- Fast deterministic routes ----------

        if self._is_calculator(prompt, words):
            return "calculator"

        if self._is_time(prompt, words):
            return "time_local"

        if self._is_date(prompt, words):
            return "date_local"

        # Weather MUST come before web (specific weather triggers)
        if self._is_weather(prompt):
            return "weather"

        # Currency MUST come before converter
        if self._is_currency(prompt, words):
            return "currency"

        if self._is_converter(prompt, words):
            return "converter"

        # Web skill check (before planner and browser) - explicit web triggers
        if self._is_web(prompt, words):
            if self.web_enabled:
                return "web"
            else:
                # Web explicitly requested but disabled - fall back to brain
                return "brain"

        # App skill check (before planner) - "open <app>" for local apps
        if self._is_app(prompt):
            return "app"

        if self._needs_planner(prompt):
            return "planner"

        if self._is_browser(prompt, words):
            return "browser"

        # ---------- AI Intent Classifier ----------

        # Only include web skill in classification if web is enabled
        available_skills = self.skill_manager.list_skills()
        if not self.web_enabled and "web" in available_skills:
            available_skills = [s for s in available_skills if s != "web"]

        prediction = self.classifier.classify(
            prompt,
            available_skills,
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

    def _is_weather(self, prompt: str) -> bool:
        """Check if prompt explicitly requests weather info (rule-based, no LLM)."""
        weather_triggers = (
            "weather in ",
            "weather for ",
            "temperature in ",
            "is it raining in ",
        )
        return any(prompt.startswith(trigger) or f" {trigger}" in f" {prompt}" for trigger in weather_triggers)

    def _is_web(self, prompt, words):
        """Check if prompt explicitly requests web search."""
        # Explicit trigger phrases that ONLY route to web skill
        web_triggers = (
            "search the web for",
            "search online for",
            "search for",
            "look up",
            "go online and search for",
            "what's the latest",
            "whats the latest",
            "what is the latest",
            "news about",
        )

        for trigger in web_triggers:
            if prompt.startswith(trigger):
                return True
            # Also check for trigger preceded by space (in middle of sentence)
            if f" {trigger}" in f" {prompt}":
                return True

        # "google" as a standalone verb - "google cats" not "go to google.com"
        # Only match if it's at the start or preceded by space and not part of a URL
        if prompt.startswith("google "):
            return True
        if " google " in f" {prompt}":
            return True

        return False

    def _is_app(self, prompt: str) -> bool:
        """Check if prompt requests opening a local application."""
        # "open <app>" at start - for local apps (not known web sites)
        known_sites = {
            "youtube", "google", "github", "reddit", "gmail",
            "wikipedia", "twitter", "x", "facebook",
            "linkedin", "stackoverflow",
        }
        if prompt.startswith("open "):
            target = prompt[5:].strip()
            # If target is a known web site, it's NOT an app (let browser handle it)
            if target in known_sites:
                return False
            # Otherwise treat as local app
            return True
        return False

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

        # "open <known_site>" at start - only for known web sites
        known_sites = {
            "youtube", "google", "github", "reddit", "gmail",
            "wikipedia", "twitter", "x", "facebook",
            "linkedin", "stackoverflow",
        }
        if prompt.startswith("open "):
            target = prompt[5:].strip()
            if target in known_sites:
                return True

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

    # Offline mode controls
    def set_web_enabled(self, enabled: bool):
        """Enable or disable web skill for this session."""
        self.web_enabled = enabled

    def is_web_enabled(self) -> bool:
        return self.web_enabled