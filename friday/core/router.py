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

            "translator": [
                "translate",
                "translation",
                "meaning in",
                "how do we say",
                "how to say",
                "what do we call",
                "what is",
                "what's"
            ],

            "currency": [
                "currency",
                "exchange",
                "exchange rate",
                "usd",
                "eur",
                "gbp",
                "inr",
                "jpy",
                "cad",
                "aud",
                "cny",
                "aed",
                "dollar",
                "dollars",
                "rupee",
                "rupees",
                "euro",
                "euros",
                "pound",
                "pounds",
                "yen"
            ],

            "converter": [
                "convert",
                "conversion"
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

            "app": [
                "open",
                "launch",
                "start",
                "run",
                "refresh apps"
            ]

        }

    def route(self, text):

        text = text.lower().strip()

        words = re.findall(r"[a-zA-Z']+", text)

        for route, keywords in self.routes.items():

            for keyword in keywords:

                if " " in keyword:

                    if keyword in text:
                        return route

                elif keyword in words:
                    return route

        return "brain"
    