from friday.services import WeatherService
from friday.nlp import EntityExtractor
from friday.skills.base import BaseSkill


class WeatherSkill(BaseSkill):

    def __init__(self):
        self.service = WeatherService()
        self.extractor = EntityExtractor()

    @property
    def name(self):
        return "weather"

    def execute(self, prompt):

        city = self.extractor.extract_location(prompt)

        if city is None:
            return "Sir, please tell me which city you want the weather for."

        countries = {
            "usa",
            "america",
            "united states",
            "india",
            "china",
            "russia",
            "canada",
            "australia",
            "germany",
            "france",
            "italy",
            "japan",
            "brazil",
            "mexico",
            "uk",
            "united kingdom",
        }

        if city.lower() in countries:
            return (
                f"Sir, weather varies across {city.title()}. "
                "Please tell me a city instead."
            )

        data = self.service.get_weather(city)

        if data is None:
            return "Sir, I couldn't find that location."

        weather_map = {
            0: "Clear Sky",
            1: "Mainly Clear",
            2: "Partly Cloudy",
            3: "Overcast",
            45: "Fog",
            48: "Fog",
            51: "Light Drizzle",
            53: "Moderate Drizzle",
            55: "Heavy Drizzle",
            61: "Light Rain",
            63: "Rain",
            65: "Heavy Rain",
            71: "Snow",
            73: "Snow",
            75: "Heavy Snow",
            80: "Rain Showers",
            81: "Rain Showers",
            82: "Heavy Rain Showers",
            95: "Thunderstorm",
            96: "Thunderstorm with Hail",
            99: "Severe Thunderstorm with Hail",
        }

        condition = weather_map.get(
            data["weather_code"],
            "Unknown",
        )

        return (
            f"Sir, the weather in {data['city']} is "
            f"{condition} with a temperature of "
            f"{data['temperature']}°C."
        )