from friday.nlp import IntentClassifier


class Router:

    def __init__(self, skill_manager):

        self.skill_manager = skill_manager
        self.classifier = IntentClassifier()

    def route(self, prompt: str) -> str:

        prompt = prompt.lower().strip()

        # ---------- Fast deterministic routes ----------

        if self._is_calculator(prompt):
            return "calculator"

        if self._is_time(prompt):
            return "time_local"

        if self._is_date(prompt):
            return "date_local"

        # Currency MUST come before converter
        if self._is_currency(prompt):
            return "currency"

        if self._is_converter(prompt):
            return "converter"

        # ---------- AI Intent Classifier ----------

        prediction = self.classifier.classify(
            prompt,
            self.skill_manager.list_skills(),
        ).strip().lower()

        if self.skill_manager.has_skill(prediction):
            return prediction

        return "brain"

    # ------------------------------------------------

    def _is_calculator(self, prompt):

        math_words = (
            "plus",
            "minus",
            "times",
            "multiplied",
            "divide",
            "divided",
            "add",
            "subtract",
        )

        if not any(ch.isdigit() for ch in prompt):
            return False

        return (
            any(word in prompt for word in math_words)
            or any(symbol in prompt for symbol in "+-*/")
        )

    def _is_time(self, prompt):

        queries = (
            "what time",
            "current time",
            "time now",
            "what's the time",
            "tell me the time",
        )

        return any(q in prompt for q in queries)

    def _is_date(self, prompt):

        queries = (
            "what is the date",
            "today's date",
            "current date",
            "what day is it",
            "tell me the date",
        )

        return any(q in prompt for q in queries)

    def _is_currency(self, prompt):

        currency_words = (

            "usd", "eur", "gbp", "jpy", "inr",

            "aud", "cad", "chf", "cny",

            "dollar", "dollars",

            "rupee", "rupees",

            "euro", "euros",

            "pound", "pounds",

            "yen",

            "currency",

            "exchange rate",

        )

        return any(word in prompt for word in currency_words)

    def _is_converter(self, prompt):

    # Never treat currency conversions as generic conversions
     if self._is_currency(prompt):
        return False

     units = (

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

    )

     return (
        "convert" in prompt
        or any(unit in prompt for unit in units)
    )
    