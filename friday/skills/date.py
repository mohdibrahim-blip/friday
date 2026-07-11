import datetime

from friday.skills.base import BaseSkill


class DateSkill(BaseSkill):

    @property
    def name(self):
        return "date"

    def execute(self, prompt):

        today = datetime.datetime.now()

        return (
            f"Sir, today's date is "
            f"{today.strftime('%A, %B %d, %Y')}."
        )
    