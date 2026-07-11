import re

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
            "meter": 1,
            "meters": 1,
            "km": 1000,
            "kilometer": 1000,
            "kilometers": 1000,

            "inch": 0.0254,
            "inches": 0.0254,
            "in": 0.0254,

            "ft": 0.3048,
            "foot": 0.3048,
            "feet": 0.3048,

            "yard": 0.9144,
            "yards": 0.9144,
            "yd": 0.9144,

            "mile": 1609.344,
            "miles": 1609.344,
            "mi": 1609.344,
        }

        self.weight = {
            "mg": 0.001,
            "g": 1,
            "gram": 1,
            "grams": 1,
            "kg": 1000,
            "kilogram": 1000,
            "kilograms": 1000,
            "kgs": 1000,
            "grams": 1,

            "lb": 453.59237,
            "lbs": 453.59237,
            "pound": 453.59237,
            "pounds": 453.59237,

            "oz": 28.349523125,
            "ounce": 28.349523125,
            "ounces": 28.349523125,
        }

    def execute(self, prompt):

        prompt = prompt.lower()

        match = re.search(
            r"(\d+(?:\.\d+)?)\s*([a-zA-Z]+)\s+(?:to|into|in)\s+([a-zA-Z]+)",
            prompt,
        )

        if not match:
            return "Sir, please use:\n10 kg in pounds"

        value = float(match.group(1))
        from_unit = match.group(2)
        to_unit = match.group(3)

        # Length
        if from_unit in self.length and to_unit in self.length:

            base = value * self.length[from_unit]
            result = base / self.length[to_unit]

            return f"Sir, {value} {from_unit} = {round(result,4)} {to_unit}"

        # Weight
        if from_unit in self.weight and to_unit in self.weight:

            base = value * self.weight[from_unit]
            result = base / self.weight[to_unit]

            return f"Sir, {value} {from_unit} = {round(result,4)} {to_unit}"

        return "Sir, that conversion is not supported yet."
    
    