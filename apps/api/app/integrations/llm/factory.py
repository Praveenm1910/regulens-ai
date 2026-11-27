from __future__ import annotations

from functools import lru_cache

from ...core.config import settings
from .base_provider import LLMProvider
from .mock_provider import MockLLMProvider
from .openai_provider import OpenAIProvider


@lru_cache
def get_llm_provider() -> LLMProvider:
    """Single provider selection point, driven entirely by configuration."""
    if settings.llm_provider == "openai":
        return OpenAIProvider()
    return MockLLMProvider()
