"""Base knowledge store interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseKnowledgeStore(ABC):
    """Abstract base class for knowledge storage and retrieval."""

    @abstractmethod
    def store(self, key: str, value: dict[str, Any], source: str) -> None:
        """Store a knowledge entry with source attribution."""
        ...

    @abstractmethod
    def retrieve(self, key: str) -> dict[str, Any] | None:
        """Retrieve a knowledge entry by key."""
        ...

    @abstractmethod
    def search(self, query: str) -> list[dict[str, Any]]:
        """Search knowledge entries by query."""
        ...

    @abstractmethod
    def validate(self, entry: dict[str, Any]) -> bool:
        """Validate a knowledge entry before storing."""
        ...
