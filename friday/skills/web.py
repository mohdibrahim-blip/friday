"""
friday/skills/web.py

Web lookup skill - searches the web and summarizes results for voice output.
"""

from friday.skills.base import BaseSkill
from friday.services.web_search_service import WebSearchService
from friday.brain import Brain
import logging

logger = logging.getLogger(__name__)


class WebSkill(BaseSkill):

    def __init__(self, brain: Brain = None, web_search_service: WebSearchService = None):
        self.brain = brain
        self.search_service = web_search_service or WebSearchService()

    @property
    def name(self):
        return "web"

    def execute(self, prompt: str) -> str:
        """
        Search the web and return a short spoken answer from snippets only.
        """
        # Extract the actual query from trigger phrases
        query = self._extract_query(prompt)
        if not query:
            return "Sir, what would you like me to look up?"

        # Check for weather-specific query
        if self._is_weather_query(prompt):
            location = self._extract_location(prompt)
            if location:
                weather_result = self.search_service.search_weather(location)
                if weather_result:
                    return self._summarize_weather(weather_result)

        # General web search
        results = self.search_service.search(query)

        if not results:
            return "Sir, I couldn't find anything on the web right now."

        # Build context from snippets
        context = self._build_context(results)

        # Ask brain to summarize with think=False
        system_prompt = """You are FRIDAY. Give a short spoken answer (1-3 sentences) using ONLY the provided search snippets.
If the snippets don't answer the question, say so plainly.
Mention the source briefly (e.g., "according to Wikipedia" or "from the web").
No markdown, no lists, no emoji, no stage directions."""

        try:
            response = self.brain.ask(
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Question: {query}\n\nSearch results:\n{context}"}
                ],
                think=False,
                skip_retrieve=True
            )
            return response.strip() if response else "Sir, I couldn't generate a response from the search results."
        except Exception as e:
            logger.exception("Web skill brain call failed")
            return "Sir, I can't reach the internet right now."

    def _extract_query(self, prompt: str) -> str:
        """Extract the search query from trigger phrases."""
        prompt_lower = prompt.lower().strip()

        triggers = [
            "search the web for",
            "search online for",
            "look up",
            "google",
            "what's the latest",
            "whats the latest",
            "what is the latest",
            "news about",
            "tell me about",
            "find out",
        ]

        for trigger in triggers:
            if prompt_lower.startswith(trigger):
                return prompt[len(trigger):].strip()
            # Also check for trigger in the middle
            idx = prompt_lower.find(f" {trigger} ")
            if idx >= 0:
                return prompt[idx + len(trigger) + 2:].strip()

        # If no trigger matched but we got here, use the whole prompt
        return prompt

    def _is_weather_query(self, prompt: str) -> bool:
        """Check if this is a weather query."""
        prompt_lower = prompt.lower()
        return any(p in prompt_lower for p in ["weather in", "weather for", "temperature in"])

    def _extract_location(self, prompt: str) -> str:
        """Extract location from weather query."""
        prompt_lower = prompt.lower()
        for prefix in ["weather in ", "weather for ", "temperature in "]:
            idx = prompt_lower.find(prefix)
            if idx >= 0:
                return prompt[idx + len(prefix):].strip()
        return ""

    def _build_context(self, results: list[dict]) -> str:
        """Build context string from search results."""
        lines = []
        for i, r in enumerate(results, 1):
            source = r.get('source', 'web')
            title = r.get('title', '')
            snippet = r.get('snippet', '')
            lines.append(f"[{i}] {source.upper()}: {title} - {snippet}")
        return "\n".join(lines)

    def _summarize_weather(self, weather_result: dict) -> str:
        """Summarize weather result for voice."""
        snippet = weather_result.get('snippet', '')
        try:
            response = self.brain.ask(
                [
                    {"role": "system", "content": "You are FRIDAY. Give a short spoken weather answer (1-2 sentences) from the data. Mention 'according to Open-Meteo'. No markdown."},
                    {"role": "user", "content": f"Weather data: {snippet}"}
                ],
                think=False,
                skip_retrieve=True
            )
            return response.strip() if response else f"Sir, according to Open-Meteo: {snippet}"
        except Exception:
            return f"Sir, according to Open-Meteo: {snippet}"