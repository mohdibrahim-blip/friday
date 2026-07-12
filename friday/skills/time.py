from datetime import datetime

from friday.skills.base import BaseSkill

class TimeSkill(BaseSkill):

    @property
    def name(self):
        return "time"

    def execute(self, prompt):
        current_time = datetime.now().strftime("%I:%M:%S %p")
        return f"Sir, the current time is {current_time}."
    