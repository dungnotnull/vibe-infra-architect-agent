"""Knowledge Brain Layer - public API."""

from vibe_infra.knowledge.base import BaseKnowledgeStore
from vibe_infra.knowledge.store import KnowledgeStore, DEFAULT_KNOWLEDGE

__all__ = [
    "BaseKnowledgeStore",
    "KnowledgeStore",
    "DEFAULT_KNOWLEDGE",
]
