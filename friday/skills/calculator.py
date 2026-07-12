from friday.skills.base import BaseSkill


class CalculatorSkill(BaseSkill):

    @property
    def name(self):
        return "calculator"

    def execute(self, prompt):
        try:
            expression = prompt.lower()
            expression = expression.replace("multiplied by", "*")
            expression = expression.replace("multiplied", "*")
            expression = expression.replace("times", "*")
            expression = expression.replace("divided by", "/")
            expression = expression.replace("divide by", "/")
            expression = expression.replace("divide", "/")
            expression = expression.replace("plus", "+")
            expression = expression.replace("minus", "-")
            expression = expression.replace("add", "+")
            expression = expression.replace("subtract", "-")

            allowed = "0123456789+-*/(). "
            expression = "".join(
                c for c in expression
                if c in allowed
            ).strip()

            if not expression:
                return None

            result = eval(expression)
            return f"Sir, the result is {result}."

        except Exception:
            return None
        