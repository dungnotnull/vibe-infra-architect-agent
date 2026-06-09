"""Base planner interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from vibe_infra.models.project import ProjectBlueprint
from vibe_infra.models.architecture import ArchitecturePlan


class BasePlanner(ABC):
    """Abstract base class for architecture planners."""

    def __init__(self, blueprint: ProjectBlueprint) -> None:
        self.blueprint = blueprint

    @abstractmethod
    def plan(self) -> ArchitecturePlan:
        """Generate an architecture plan from the project blueprint."""
        ...
