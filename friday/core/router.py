class Router:

    def route(self, text):

        text = text.lower().strip()

        if text.startswith("remember"):
            return "memory"

        if text.startswith("open"):
            return "skill"

        if text.startswith("calculate"):
            return "calculator"

        return "brain"
    