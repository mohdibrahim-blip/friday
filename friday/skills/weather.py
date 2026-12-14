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

    def execute(self, prompt, voice_mode=False):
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
            return "Sir, I couldn't find that location or connect to the weather service."

        temp = data.get("temperature")
        condition = data.get("condition", "unknown")
        city_name = data.get("city", city)
        wind = data.get("wind_speed")

        # Format temperature nicely (avoid decimal split issues in sentence counter)
        temp_str = f"{int(round(temp))}" if temp is not None else "unknown"
        wind_str = f"{int(round(wind))}" if wind is not None else None

        # Build response: 1-2 sentences, mention Open-Meteo
        if voice_mode:
            # Shorter for voice
            if wind_str is not None:
                answer = (
                    f"It's {temp_str} degrees and {condition} in {city_name}, "
                    f"with wind at {wind_str} km/h. Source: Open-Meteo."
                )
            else:
                answer = (
                    f"It's {temp_str} degrees and {condition} in {city_name}. "
                    f"Source: Open-Meteo."
                )
        else:
            # Text mode - slightly more detail
            if wind_str is not None:
                answer = (
                    f"The weather in {city_name} is {condition} with a temperature of "
                    f"{temp_str}°C and wind at {wind_str} km/h. Source: Open-Meteo."
                )
            else:
                answer = (
                    f"The weather in {city_name} is {condition} with a temperature of "
                    f"{temp_str}°C. Source: Open-Meteo."
                )

        return answer