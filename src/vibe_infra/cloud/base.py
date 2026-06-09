"""Base cloud deployment engine interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from vibe_infra.models.architecture import ArchitecturePlan
from vibe_infra.models.cloud import CloudDeployment


class BaseCloudEngine(ABC):
    """Abstract base class for cloud deployment engines."""

    def __init__(self, plan: ArchitecturePlan) -> None:
        self.plan = plan

    @abstractmethod
    def generate(self) -> CloudDeployment:
        """Generate cloud deployment configuration."""
        ...
