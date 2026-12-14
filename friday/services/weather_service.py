import urllib.request
import urllib.error
import json


class WeatherService:

    WEATHER_CODE_MAP = {
        0: "clear sky",
        1: "mainly clear",
        2: "partly cloudy",
        3: "overcast",
        45: "fog",
        48: "depositing rime fog",
        51: "light drizzle",
        53: "moderate drizzle",
        55: "heavy drizzle",
        56: "light freezing drizzle",
        57: "dense freezing drizzle",
        61: "slight rain",
        63: "moderate rain",
        65: "heavy rain",
        66: "light freezing rain",
        67: "heavy freezing rain",
        71: "slight snow fall",
        73: "moderate snow fall",
        75: "heavy snow fall",
        77: "snow grains",
        80: "slight rain showers",
        81: "moderate rain showers",
        82: "violent rain showers",
        85: "slight snow showers",
        86: "heavy snow showers",
        95: "thunderstorm",
        96: "thunderstorm with slight hail",
        99: "thunderstorm with heavy hail",
    }

    def _fetch_json(self, url: str, timeout: float = 5.0):
        """Fetch JSON from URL with timeout."""
        try:
            with urllib.request.urlopen(url, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError, TimeoutError):
            return None

    def get_weather(self, city: str):
        """Get current weather for a city.

        Returns dict with keys: city, temperature, weather_code, condition, wind_speed
        Returns None if city not found or network error.
        """
        # Geocode the city
        geo_url = (
            f"https://geocoding-api.open-meteo.com/v1/search"
            f"?name={urllib.parse.quote(city)}&count=1&language=en"
        )

        geo_data = self._fetch_json(geo_url)
        if not geo_data or "results" not in geo_data or not geo_data["results"]:
            return None

        location = geo_data["results"][0]
        latitude = location["latitude"]
        longitude = location["longitude"]
        city_name = location["name"]

        # Get current weather
        weather_url = (
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={latitude}"
            f"&longitude={longitude}"
            f"&current=temperature_2m,weather_code,wind_speed_10m"
            f"&timezone=auto"
        )

        weather_data = self._fetch_json(weather_url)
        if not weather_data or "current" not in weather_data:
            return None

        current = weather_data["current"]
        weather_code = current.get("weather_code", 0)
        condition = self.WEATHER_CODE_MAP.get(weather_code, "unknown")

        return {
            "city": city_name,
            "temperature": current.get("temperature_2m"),
            "weather_code": weather_code,
            "condition": condition,
            "wind_speed": current.get("wind_speed_10m"),
        }