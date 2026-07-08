from datetime import datetime


class TimeSkill:

    def execute(self, prompt):

        current_time = datetime.now().strftime("%I:%M:%S %p")

        return f"Sir, the current time is {current_time}."