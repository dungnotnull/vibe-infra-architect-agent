"""Base security engine interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from vibe_infra.models.architecture import ArchitecturePlan
from vibe_infra.models.infrastructure import InfrastructureOutput
from vibe_infra.models.security import SecurityOutput


class BaseSecurityEngine(ABC):
    """Abstract base class for security engines."""

    def __init__(self, plan: ArchitecturePlan, infra: InfrastructureOutput) -> None:
        self.plan = plan
        self.infra = infra

    @abstractmethod
    def generate(self) -> SecurityOutput:
        """Generate security configuration."""
        ...
