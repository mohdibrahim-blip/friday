from friday.skills.base import BaseSkill


class CalculatorSkill(BaseSkill):

    @property
    def name(self):
        return "calculator"

    def execute(self, prompt):

        try:

            allowed = "0123456789+-*/(). "

            expression = "".join(
                c for c in prompt
                if c in allowed
            ).strip()

            if not expression:
                return None

            result = eval(expression)

            return f"Sir, the result is {result}."

        except Exception:
            return None