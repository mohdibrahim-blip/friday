from datetime import datetime


class DateSkill:

    def execute(self, prompt):

        today = datetime.now().strftime("%A, %d %B %Y")

        return f"Sir, today is {today}."
    