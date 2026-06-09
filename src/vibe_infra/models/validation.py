"""Validation models — the output of Layer 5 (Validation Sandbox)."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ValidationStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    WARNING = "warning"


class ValidationCheck(BaseModel):
    """A single validation check."""

    name: str
    status: ValidationStatus = ValidationStatus.SKIPPED
    message: str = ""
    duration_seconds: float = 0.0
    details: dict[str, Any] = Field(default_factory=dict)


class ValidationResult(BaseModel):
    """Complete validation result — Layer 5 output."""

    overall: ValidationStatus = ValidationStatus.SKIPPED
    checks: list[ValidationCheck] = Field(default_factory=list)
    docker_build_ok: bool | None = None
    container_startup_ok: bool | None = None
    health_check_ok: bool | None = None
    network_ok: bool | None = None
    proxy_routing_ok: bool | None = None

    # Logs
    build_logs: str = ""
    runtime_logs: str = ""

    def add_check(self, check: ValidationCheck) -> None:
        self.checks.append(check)

    def compute_overall(self) -> None:
        """Compute overall status from individual checks."""
        if not self.checks:
            return
        statuses = {c.status for c in self.checks}
        if ValidationStatus.FAILED in statuses:
            self.overall = ValidationStatus.FAILED
        elif ValidationStatus.WARNING in statuses:
            self.overall = ValidationStatus.WARNING
        elif statuses <= {ValidationStatus.PASSED, ValidationStatus.SKIPPED}:
            self.overall = ValidationStatus.PASSED

    class Config:
        extra = "allow"
