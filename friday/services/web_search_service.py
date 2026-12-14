"""
friday/services/web_search_service.py

Lightweight web search service using requests-based APIs.
No browser automation, no Selenium.
"""

import requests
import wikipedia
from duckduckgo_search import DDGS
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)

# Local log file for outbound web requests (query only)
_WEB_REQUEST_LOG = os.path.join(os.path.dirname(__file__), "..", "..", "web_requests.log")


def _log_request(query: str):
    """Log outbound web request (query only) to local file."""
    try:
        from datetime import datetime
        with open(_WEB_REQUEST_LOG, "a", encoding="utf-8") as f:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"[{timestamp}] {query}\n")
    except Exception:
        pass  # Never fail the main flow for logging


class WebSearchService:
    """Web search service with multiple backends, 5s timeout."""

    def __init__(self, timeout: int = 5):
        self.timeout = timeout
        # Configure wikipedia
        wikipedia.set_rate_limiting(True)

    def search(self, query: str) -> list[dict]:
        """
        Search the web and return top 3 results as list of dicts:
        [{'source': 'duckduckgo', 'title': ..., 'snippet': ..., 'url': ...}, ...]
        """
        _log_request(query)
        results = []

        # 1. Try DuckDuckGo (general web search)
        try:
            with DDGS(timeout=self.timeout) as ddgs:
                for r in ddgs.text(query, max_results=3):
                    results.append({
                        'source': 'web',
                        'title': r.get('title', ''),
                        'snippet': r.get('body', ''),
                        'url': r.get('href', '')
                    })
        except Exception as e:
            logger.warning(f"DuckDuckGo search failed: {e}")

        # 2. Try Wikipedia (for factual/encyclopedic queries)
        try:
            search_results = wikipedia.search(query, results=3)
            for title in search_results:
                try:
                    page = wikipedia.page(title, auto_suggest=False, redirect=True)
                    summary = page.summary[:500]  # Limit snippet length
                    results.append({
                        'source': 'wikipedia',
                        'title': page.title,
                        'snippet': summary,
                        'url': page.url
                    })
                except (wikipedia.DisambiguationError, wikipedia.PageError):
                    continue
                except Exception as e:
                    logger.warning(f"Wikipedia page fetch failed for {title}: {e}")
        except Exception as e:
            logger.warning(f"Wikipedia search failed: {e}")

        return results[:3]  # Top 3 total

    def search_weather(self, location: str) -> Optional[dict]:
        """Search weather using Open-Meteo (same as WeatherService)."""
        _log_request(f"weather in {location}")
        try:
            # Geocode
            geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={location}&count=1"
            geo_resp = requests.get(geo_url, timeout=self.timeout).json()

            if "results" not in geo_resp or not geo_resp["results"]:
                return None

            loc = geo_resp["results"][0]
            lat, lon = loc["latitude"], loc["longitude"]

            # Weather
            weather_url = (
                f"https://api.open-meteo.com/v1/forecast"
                f"?latitude={lat}&longitude={lon}"
                f"&current=temperature_2m,weather_code,relative_humidity_2m,wind_speed_10m"
            )
            weather_resp = requests.get(weather_url, timeout=self.timeout).json()

            current = weather_resp.get("current", {})
            return {
                'source': 'open-meteo',
                'title': f"Weather in {loc['name']}",
                'snippet': (
                    f"Temperature: {current.get('temperature_2m')}°C, "
                    f"Condition code: {current.get('weather_code')}, "
                    f"Humidity: {current.get('relative_humidity_2m')}%, "
                    f"Wind: {current.get('wind_speed_10m')} km/h"
                ),
                'url': f"https://open-meteo.com/en/docs#latitude={lat}&longitude={lon}"
            }
        except Exception as e:
            logger.warning(f"Open-Meteo weather search failed: {e}")
            return None