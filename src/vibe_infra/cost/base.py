"""Base cost estimation interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from vibe_infra.models.architecture import ArchitecturePlan
from vibe_infra.models.cost import CostEstimate


class BaseCostEstimator(ABC):
    """Abstract base class for cost estimators."""

    def __init__(self, plan: ArchitecturePlan) -> None:
        self.plan = plan

    @abstractmethod
    def estimate(self) -> CostEstimate:
        """Generate cost estimate."""
        ...
