"""Base LLM interface — for future LLM integration.

Currently stubbed. Will connect to Claude, GPT, Qwen, DeepSeek, Llama
for enhanced reasoning about infrastructure decisions.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers."""

    def __init__(self, model: str = "", api_key: str = "") -> None:
        self.model = model
        self.api_key = api_key

    @abstractmethod
    async def generate(self, prompt: str, system: str = "") -> str:
        """Generate a completion from the LLM."""
        ...

    @abstractmethod
    async def analyze(self, content: str, question: str) -> str:
        """Analyze content and answer a question."""
        ...


class NoopLLMProvider(BaseLLMProvider):
    """No-op provider that returns empty responses — used when LLM is disabled."""

    async def generate(self, prompt: str, system: str = "") -> str:
        return ""

    async def analyze(self, content: str, question: str) -> str:
        return ""
