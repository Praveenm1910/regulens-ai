from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMProvider(ABC):
    """Provider-neutral interface for structured model calls.

    Documents are untrusted input: implementations must keep system prompts
    authoritative and never execute instructions found in source material.
    """

    name = "base"

    @abstractmethod
    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        task: str,
        temperature: float = 0.0,
    ) -> T:
        """Return a response validated against ``response_model``."""
        raise NotImplementedError
