"""
Tests for weather skill:
- city found (mock HTTP)
- city not found
- offline (network error)
- 4-sentence cap on all routes
"""

import unittest
from unittest.mock import patch, MagicMock
import json
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from friday.skills.weather import WeatherSkill
from friday.services.weather_service import WeatherService
from friday.core.friday import Friday


class TestWeatherSkill(unittest.TestCase):

    @patch('friday.services.weather_service.urllib.request.urlopen')
    def test_city_found(self, mock_urlopen):
        """Test successful weather fetch for a known city."""
        # Mock geocoding response
        geo_response = {
            "results": [
                {"name": "London", "latitude": 51.5074, "longitude": -0.1278, "country": "United Kingdom"}
            ]
        }
        # Mock weather response
        weather_response = {
            "current": {
                "temperature_2m": 18.5,
                "weather_code": 2,
                "wind_speed_10m": 12.0
            }
        }

        # Create context manager mocks
        geo_mock = MagicMock()
        geo_mock.__enter__ = MagicMock(return_value=MagicMock(read=lambda: json.dumps(geo_response).encode()))
        geo_mock.__exit__ = MagicMock(return_value=False)

        weather_mock = MagicMock()
        weather_mock.__enter__ = MagicMock(return_value=MagicMock(read=lambda: json.dumps(weather_response).encode()))
        weather_mock.__exit__ = MagicMock(return_value=False)

        mock_urlopen.side_effect = [geo_mock, weather_mock]

        skill = WeatherSkill()
        result = skill.execute("weather in london", voice_mode=True)

        self.assertIn("18", result)  # temperature
        self.assertIn("partly cloudy", result.lower())  # condition for code 2
        self.assertIn("London", result)
        self.assertIn("Open-Meteo", result)
        # Should be 1-2 sentences
        sentences = [s.strip() for s in result.split('.') if s.strip()]
        self.assertLessEqual(len(sentences), 2)

    @patch('friday.services.weather_service.urllib.request.urlopen')
    def test_city_not_found(self, mock_urlopen):
        """Test city not found returns appropriate message."""
        geo_response = {"results": []}

        geo_mock = MagicMock()
        geo_mock.__enter__ = MagicMock(return_value=MagicMock(read=lambda: json.dumps(geo_response).encode()))
        geo_mock.__exit__ = MagicMock(return_value=False)

        mock_urlopen.return_value = geo_mock

        skill = WeatherSkill()
        result = skill.execute("weather in nonexistentcity123", voice_mode=True)

        self.assertIn("couldn't find", result.lower())

    @patch('friday.services.weather_service.urllib.request.urlopen')
    def test_offline_network_error(self, mock_urlopen):
        """Test network error handling."""
        import urllib.error
        mock_urlopen.side_effect = urllib.error.URLError("No internet")

        skill = WeatherSkill()
        result = skill.execute("weather in london", voice_mode=True)

        self.assertIn("couldn't find", result.lower())


class TestFourSentenceCap(unittest.TestCase):
    """Test 4-sentence cap on voice_mode answers across all routes."""

    def setUp(self):
        self.friday = Friday()

    def test_time_route_cap(self):
        """Time route should be short anyway."""
        result = self.friday.ask("what time is it", voice_mode=True)
        sentences = [s.strip() for s in result.split('.') if s.strip()]
        self.assertLessEqual(len(sentences), 4)

    def test_date_route_cap(self):
        """Date route should be short."""
        result = self.friday.ask("what is the date", voice_mode=True)
        sentences = [s.strip() for s in result.split('.') if s.strip()]
        self.assertLessEqual(len(sentences), 4)

    def test_calculator_route_cap(self):
        """Calculator route should be short."""
        result = self.friday.ask("what is 2 plus 2", voice_mode=True)
        sentences = [s.strip() for s in result.split('.') if s.strip()]
        self.assertLessEqual(len(sentences), 4)

    def test_brain_route_cap(self):
        """Brain route should be capped at 4 sentences."""
        # This will call the LLM - just check it doesn't exceed 4 sentences
        result = self.friday.ask("tell me a very long story about a dragon", voice_mode=True)
        if result:  # Could be None if planner skill fails
            sentences = [s.strip() for s in result.split('.') if s.strip()]
            self.assertLessEqual(len(sentences), 4)

    def test_cap_sentences_helper(self):
        """Test the _cap_sentences helper directly."""
        long_text = "One. Two. Three. Four. Five. Six."
        capped = self.friday._cap_sentences(long_text, 4)
        sentences = [s.strip() for s in capped.split('.') if s.strip()]
        self.assertEqual(len(sentences), 4)
        self.assertEqual(capped, "One. Two. Three. Four.")

        # Test short text unchanged
        short = "One. Two."
        self.assertEqual(self.friday._cap_sentences(short, 4), short)


class TestRouterWeather(unittest.TestCase):
    """Test router correctly routes weather queries."""

    def setUp(self):
        self.friday = Friday()

    def test_weather_in_city(self):
        route = self.friday.router.route("weather in london")
        self.assertEqual(route, "weather")

    def test_weather_for_city(self):
        route = self.friday.router.route("weather for paris")
        self.assertEqual(route, "weather")

    def test_temperature_in_city(self):
        route = self.friday.router.route("temperature in tokyo")
        self.assertEqual(route, "weather")

    def test_is_it_raining_in_city(self):
        route = self.friday.router.route("is it raining in berlin")
        self.assertEqual(route, "weather")

    def test_weather_in_middle(self):
        route = self.friday.router.route("tell me the weather in mumbai")
        self.assertEqual(route, "weather")


if __name__ == "__main__":
    unittest.main(verbosity=2)