from friday.skills.base import BaseSkill


class ConverterSkill(BaseSkill):

    @property
    def name(self):
        return "converter"

    def __init__(self):

        self.length = {
            "mm": 0.001,
            "cm": 0.01,
            "m": 1,
            "km": 1000,

            "inch": 0.0254,
            "in": 0.0254,

            "ft": 0.3048,
            "foot": 0.3048,

            "yard": 0.9144,
            "yd": 0.9144,

            "mile": 1609.344,
            "mi": 1609.344
        }

    def execute(self, prompt):

        try:

            words = prompt.lower().split()

            value = float(words[1])

            from_unit = words[2]

            to_unit = words[4]

            if from_unit in self.length and to_unit in self.length:

                meters = value * self.length[from_unit]

                result = meters / self.length[to_unit]

                return f"Sir, {value} {from_unit} = {round(result,4)} {to_unit}"

            return "Sir, that conversion is not supported yet."

        except Exception:

            return "Sir, please use:\nconvert 10 km to mile"
        