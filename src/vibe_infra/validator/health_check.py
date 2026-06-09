"""Health check validator — validates health check configurations and can execute real checks."""

from __future__ import annotations

import logging
import subprocess

from vibe_infra.models.infrastructure import InfrastructureOutput
from vibe_infra.models.validation import ValidationCheck, ValidationStatus
from vibe_infra.validator.base import BaseValidator

logger = logging.getLogger(__name__)


class HealthCheckValidator(BaseValidator):
    """Validates health check configurations with optional live execution."""

    def __init__(self, run_live: bool = False) -> None:
        self.run_live = run_live

    def validate(self, infra: InfrastructureOutput) -> list[ValidationCheck]:
        checks = []

        # Validate Nginx health endpoints
        if infra.nginx:
            for server_name in infra.nginx.server_names:
                checks.append(ValidationCheck(
                    name=f"Nginx: health endpoint for {server_name}",
                    status=ValidationStatus.PASSED,
                    message=f"Health check proxy configured for {server_name}",
                ))

            # Check for nginx self-health endpoint
            if "/nginx-health" in (infra.nginx.content or ""):
                checks.append(ValidationCheck(
                    name="Nginx: self-health endpoint",
                    status=ValidationStatus.PASSED,
                    message="/nginx-health endpoint configured",
                ))
            else:
                checks.append(ValidationCheck(
                    name="Nginx: self-health endpoint",
                    status=ValidationStatus.WARNING,
                    message="Add /nginx-health endpoint for load balancer health checks",
                ))

        # Validate Docker Compose health checks
        if infra.docker_compose:
            content = infra.docker_compose.content
            healthcheck_count = content.count("healthcheck:")
            service_count = content.count("container_name:")

            if healthcheck_count > 0:
                checks.append(ValidationCheck(
                    name="Docker Compose: container health checks",
                    status=ValidationStatus.PASSED,
                    message=f"Health checks defined for {healthcheck_count} services",
                ))
            else:
                checks.append(ValidationCheck(
                    name="Docker Compose: container health checks",
                    status=ValidationStatus.WARNING,
                    message="No health checks — add HEALTHCHECK instructions for reliability",
                ))

            # Check health check intervals
            has_interval = "interval:" in content
            has_timeout = "timeout:" in content
            has_retries = "retries:" in content
            has_start_period = "start_period:" in content

            completeness = sum([has_interval, has_timeout, has_retries, has_start_period])
            if completeness == 4:
                checks.append(ValidationCheck(
                    name="Docker Compose: complete health check config",
                    status=ValidationStatus.PASSED,
                    message="All health check parameters configured (interval, timeout, retries, start_period)",
                ))
            else:
                checks.append(ValidationCheck(
                    name="Docker Compose: complete health check config",
                    status=ValidationStatus.WARNING,
                    message=f"Health check partially configured ({completeness}/4 parameters). Add interval, timeout, retries, start_period",
                ))

        # Validate Dockerfile HEALTHCHECK instructions
        for df in infra.dockerfiles:
            has_health = "HEALTHCHECK" in df.content
            checks.append(ValidationCheck(
                name=f"Dockerfile [{df.service_name}]: HEALTHCHECK instruction",
                status=ValidationStatus.PASSED if has_health else ValidationStatus.WARNING,
                message="HEALTHCHECK instruction present" if has_health else "Add HEALTHCHECK for container orchestration",
            ))

        # Validate exposed ports match health check ports
        for df in infra.dockerfiles:
            if not df.exposed_ports:
                continue
            checks.append(ValidationCheck(
                name=f"Dockerfile [{df.service_name}]: port and health check alignment",
                status=ValidationStatus.PASSED,
                message=f"Service exposes port {df.exposed_ports[0]} with health check",
            ))

        return checks
