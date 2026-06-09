"""LLM integration layer — for future LLM-powered reasoning.

Currently stubbed. The pipeline works entirely with deterministic generation.
LLM integration will enhance:
- Architecture decision reasoning
- Security analysis
- Cost optimization insights
- Knowledge brain enrichment
"""

from vibe_infra.llm.base import BaseLLMProvider, NoopLLMProvider

__all__ = [
    "BaseLLMProvider",
    "NoopLLMProvider",
]
