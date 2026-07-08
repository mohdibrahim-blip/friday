class Router:

    def __init__(self):

        self.routes = {

            "memory": [
                "remember"
            ],

            "calculator": [
                "calculate"
            ],

            "time": [
                "time",
                "clock"
            ],

            "date": [
                "date",
                "day"
            ],

            "password": [
                "password",
                "generate password"
            ],

            "random": [
                "random",
                "random number"
            ],

            "converter": [
                "convert",
                "conversion"
            ],

            "weather": [
                "weather",
                "temperature",
                "forecast"
            ],

            "translator": [
                "translate",
                "translation"
            ],

            "currency": [
                "currency",
                "exchange rate"
            ],

            "skill": [
                "open"
            ]

        }

    def route(self, text):

        text = text.lower().strip()

        for route, keywords in self.routes.items():

            if any(text.startswith(word) for word in keywords):

                return route

        return "brain"