"""Gemini / generative AI integration placeholder (no network calls in Day 1)."""

from typing import Any

from core.config import get_settings


class AIService:
    """Future: build prompts, call Gemini Flash, parse structured outputs."""

    def __init__(self) -> None:
        self._settings = get_settings()

    async def generate_reply(self, user_message: str, context: dict[str, Any] | None = None) -> str:
        """
        Placeholder reply path. When GEMINI_API_KEY is configured, this will call the model.
        Day 1: returns a static string so routes remain testable without billing.
        """
        _ = self._settings.gemini_api_key
        _ = context
        return f"Echo: {user_message}"
