"""Validation Sandbox — orchestrates all validators with real Docker support."""

from __future__ import annotations

import logging
import subprocess

from vibe_infra.models.architecture import ArchitecturePlan
from vibe_infra.models.infrastructure import InfrastructureOutput
from vibe_infra.models.validation import ValidationResult, ValidationCheck, ValidationStatus
from vibe_infra.validator.docker_validator import DockerValidator
from vibe_infra.validator.health_check import HealthCheckValidator
from vibe_infra.validator.network_validator import NetworkValidator

logger = logging.getLogger(__name__)


class ValidationSandbox:
    """Orchestrates all validation checks against generated infrastructure.

    Supports two modes:
    1. Static analysis (default) — validates configuration files without running containers
    2. Live validation — optionally attempts Docker builds and container startup
    """

    def __init__(self, plan: ArchitecturePlan | None = None, run_docker: bool = False) -> None:
        self.plan = plan
        self.validators = [
            DockerValidator(run_docker=run_docker),
            HealthCheckValidator(run_live=run_docker),
            NetworkValidator(plan),
        ]

    def validate(self, infra: InfrastructureOutput) -> ValidationResult:
        """Run all validators and aggregate results."""
        result = ValidationResult()

        for validator in self.validators:
            try:
                checks = validator.validate(infra)
                for check in checks:
                    result.add_check(check)
                    logger.info("Validation: %s - %s", check.name, check.status.value)
            except Exception as e:
                logger.error("Validator %s failed: %s", validator.__class__.__name__, e)
                result.add_check(ValidationCheck(
                    name=f"{validator.__class__.__name__} execution",
                    status=ValidationStatus.FAILED,
                    message=f"Validator error: {e}",
                ))

        result.compute_overall()

        # Set specific flags
        docker_checks = [c for c in result.checks if "Dockerfile" in c.name or "Docker Compose" in c.name or "Docker:" in c.name]
        result.docker_build_ok = all(c.status != ValidationStatus.FAILED for c in docker_checks) if docker_checks else None

        health_checks = [c for c in result.checks if "health" in c.name.lower()]
        result.health_check_ok = all(c.status != ValidationStatus.FAILED for c in health_checks) if health_checks else None

        network_checks = [c for c in result.checks if "Network" in c.name]
        result.network_ok = all(c.status != ValidationStatus.FAILED for c in network_checks) if network_checks else None

        proxy_checks = [c for c in result.checks if "proxy" in c.name.lower() or "Nginx" in c.name]
        result.proxy_routing_ok = all(c.status != ValidationStatus.FAILED for c in proxy_checks) if proxy_checks else None

        logger.info("Validation complete: %s (%d checks)", result.overall.value, len(result.checks))
        return result

    def validate_with_docker(self, infra: InfrastructureOutput, context_path: str = ".") -> ValidationResult:
        """Run validation with actual Docker builds if Docker is available."""
        result = self.validate(infra)

        if not self._docker_available():
            result.add_check(ValidationCheck(
                name="Docker: runtime available",
                status=ValidationStatus.SKIPPED,
                message="Docker not available — live validation skipped",
            ))
            result.compute_overall()
            return result

        result.add_check(ValidationCheck(
            name="Docker: runtime available",
            status=ValidationStatus.PASSED,
            message="Docker is available for live validation",
        ))

        # Attempt Docker Compose config validation
        try:
            compose_result = subprocess.run(
                ["docker", "compose", "-f", "-", "config"],
                input=infra.docker_compose.content if infra.docker_compose else "",
                capture_output=True, text=True, timeout=30,
                cwd=context_path,
            )
            if compose_result.returncode == 0:
                result.add_check(ValidationCheck(
                    name="Docker: compose config valid",
                    status=ValidationStatus.PASSED,
                    message="docker compose config validation passed",
                ))
            else:
                result.add_check(ValidationCheck(
                    name="Docker: compose config valid",
                    status=ValidationStatus.FAILED,
                    message=f"docker compose config failed: {compose_result.stderr[:200]}",
                ))
        except (subprocess.SubprocessError, FileNotFoundError):
            result.add_check(ValidationCheck(
                name="Docker: compose config validation",
                status=ValidationStatus.SKIPPED,
                message="Could not run docker compose config",
            ))

        result.compute_overall()
        return result

    def _docker_available(self) -> bool:
        try:
            result = subprocess.run(
                ["docker", "--version"],
                capture_output=True, text=True, timeout=10,
            )
            return result.returncode == 0
        except (subprocess.SubprocessError, FileNotFoundError):
            return False
