import re


class Router:

    def __init__(self):

        self.routes = {

            "memory": [
                "remember",
                "memorize",
                "store",
                "save"
            ],

            "calculator": [
                "calculate",
                "calc",
                "plus",
                "minus",
                "multiply",
                "multiplied",
                "times",
                "divide",
                "divided",
                "add",
                "subtract"
            ],

            "time": [
                "time",
                "clock"
            ],

            "date": [
                "date",
                "day",
                "today"
            ],

            "password": [
                "password",
                "passcode"
            ],

            "random": [
                "random"
            ],

            "converter": [
                "convert",
                "conversion",
                "into",
                "to"
            ],

            "weather": [
                "weather",
                "temperature",
                "forecast",
                "rain",
                "snow",
                "humidity",
                "wind",
                "climate"
            ],

            "translator": [
                "translate",
                "translation",
                "meaning in"
            ],

            "currency": [
                "currency",
                "exchange",
                "exchange rate",
                "usd",
                "eur",
                "inr",
                "dollar",
                "rupee"
            ],

            "app": [

                 "open",

                 "launch",

                 "start",

                 "run",

                 "refresh apps"

                ]
            

        }

    def route(self, text):

        text = text.lower()

        # Split into actual words only
        words = re.findall(r"[a-zA-Z']+", text)

        # Check every route
        for route, keywords in self.routes.items():

            for keyword in keywords:

                # Multi-word keyword
                if " " in keyword:

                    if keyword in text:
                        return route

                # Single-word keyword
                elif keyword in words:
                    return route

        return "brain"
    