import requests


class WeatherService:

    def get_weather(self, city):

        geo_url = (
            f"https://geocoding-api.open-meteo.com/v1/search"
            f"?name={city}&count=1"
        )

        geo_response = requests.get(geo_url).json()

        if "results" not in geo_response:
            return None

        location = geo_response["results"][0]

        latitude = location["latitude"]
        longitude = location["longitude"]

        weather_url = (
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={latitude}"
            f"&longitude={longitude}"
            f"&current=temperature_2m,weather_code"
        )

        weather_response = requests.get(weather_url).json()

        return {
            "city": location["name"],
            "temperature": weather_response["current"]["temperature_2m"],
            "weather_code": weather_response["current"]["weather_code"]
        }