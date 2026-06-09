"""Base generator interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from vibe_infra.models.architecture import ArchitecturePlan
from vibe_infra.models.infrastructure import InfrastructureOutput


class BaseGenerator(ABC):
    """Abstract base class for infrastructure generators."""

    def __init__(self, plan: ArchitecturePlan) -> None:
        self.plan = plan

    @abstractmethod
    def generate(self) -> InfrastructureOutput:
        """Generate infrastructure output from the architecture plan."""
        ...
