"""Environment-driven settings.

Minimal settings container for the AI service layer. In production this
would typically be a Pydantic BaseSettings; kept plain here so the
reference implementation runs with only the standard library.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class Settings:
    # Provider API keys — any subset may be set. Providers without keys
    # are skipped by the fallback chain.
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    openai_api_key: str = ""
    openai_model: str = "gpt-5-mini"

    anthropic_api_key: str = ""
    anthropic_model: str = "claude-haiku-4-5"

    # Comma-separated ordering; unknown or unavailable providers are dropped.
    ai_fallback_chain: str = "gemini,openai,anthropic"
    ai_fallback_enabled: bool = True


def _load() -> Settings:
    return Settings(
        gemini_api_key=os.environ.get("GEMINI_API_KEY", ""),
        gemini_model=os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
        openai_api_key=os.environ.get("OPENAI_API_KEY", ""),
        openai_model=os.environ.get("OPENAI_MODEL", "gpt-5-mini"),
        anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
        anthropic_model=os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5"),
        ai_fallback_chain=os.environ.get("AI_FALLBACK_CHAIN", "gemini,openai,anthropic"),
        ai_fallback_enabled=os.environ.get("AI_FALLBACK_ENABLED", "true").lower() == "true",
    )


settings = _load()
