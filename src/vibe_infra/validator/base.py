"""Base validator interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from vibe_infra.models.infrastructure import InfrastructureOutput
from vibe_infra.models.validation import ValidationResult, ValidationCheck, ValidationStatus


class BaseValidator(ABC):
    """Abstract base class for validation checks."""

    @abstractmethod
    def validate(self, infra: InfrastructureOutput) -> ValidationCheck:
        """Run a single validation check against the generated infrastructure."""
        ...
