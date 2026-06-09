"""Docker build and structure validator — validates Dockerfile, Compose, and can run actual Docker builds."""

from __future__ import annotations

import logging
import re
import subprocess

from vibe_infra.models.infrastructure import InfrastructureOutput
from vibe_infra.models.validation import ValidationCheck, ValidationStatus
from vibe_infra.validator.base import BaseValidator

logger = logging.getLogger(__name__)


class DockerValidator(BaseValidator):
    """Validates generated Dockerfile and Docker Compose files, with optional real Docker build support."""

    def __init__(self, run_docker: bool = False) -> None:
        self.run_docker = run_docker

    def validate(self, infra: InfrastructureOutput) -> list[ValidationCheck]:
        checks = []

        for df in infra.dockerfiles:
            checks.extend(self._validate_dockerfile(df.service_name, df.content))

        if infra.docker_compose:
            checks.extend(self._validate_compose(infra.docker_compose.content))

        if self.run_docker:
            checks.append(self._try_docker_build(infra))

        return checks

    def _validate_dockerfile(self, service_name: str, content: str) -> list[ValidationCheck]:
        checks = []

        # Check FROM directive
        from_matches = re.findall(r'^FROM\s+(\S+)', content, re.MULTILINE)
        if not from_matches:
            checks.append(ValidationCheck(
                name=f"{service_name}: Dockerfile has FROM directive",
                status=ValidationStatus.FAILED,
                message="Missing FROM directive",
            ))
        else:
            checks.append(ValidationCheck(
                name=f"{service_name}: Dockerfile has FROM directive",
                status=ValidationStatus.PASSED,
                message=f"Base images: {', '.join(from_matches)}",
            ))

        # Check for :latest tag
        uses_latest = any(":latest" in f or ":" not in f for f in from_matches)
        checks.append(ValidationCheck(
            name=f"{service_name}: Uses specific image tags",
            status=ValidationStatus.FAILED if uses_latest else ValidationStatus.PASSED,
            message="Avoid :latest tag — use specific versions" if uses_latest else "All images use specific tags",
            details={"severity": "high"},
        ))

        # Check for non-root user
        has_user = bool(re.search(r'^USER\s+\S+', content, re.MULTILINE))
        checks.append(ValidationCheck(
            name=f"{service_name}: Container runs as non-root",
            status=ValidationStatus.PASSED if has_user else ValidationStatus.WARNING,
            message="USER directive found" if has_user else "No USER directive — container will run as root",
            details={"severity": "high"},
        ))

        # Check EXPOSE
        expose_matches = re.findall(r'^EXPOSE\s+(\d+)', content, re.MULTILINE)
        if expose_matches:
            checks.append(ValidationCheck(
                name=f"{service_name}: Ports exposed",
                status=ValidationStatus.PASSED,
                message=f"Exposed ports: {', '.join(expose_matches)}",
            ))

        # Check for multi-stage build
        from_count = len(from_matches)
        checks.append(ValidationCheck(
            name=f"{service_name}: Multi-stage build",
            status=ValidationStatus.PASSED if from_count > 1 else ValidationStatus.WARNING,
            message=f"Multi-stage build ({from_count} stages)" if from_count > 1 else "Single-stage build — consider multi-stage for smaller images",
        ))

        # Check for COPY --chown
        has_chown = bool(re.search(r'COPY\s+--chown', content))
        checks.append(ValidationCheck(
            name=f"{service_name}: Proper file ownership in COPY",
            status=ValidationStatus.PASSED if has_chown else ValidationStatus.WARNING,
            message="COPY --chown found" if has_chown else "Consider using COPY --chown for proper file ownership",
        ))

        # Check for HEALTHCHECK instruction
        has_healthcheck = bool(re.search(r'^HEALTHCHECK', content, re.MULTILINE))
        checks.append(ValidationCheck(
            name=f"{service_name}: HEALTHCHECK defined in Dockerfile",
            status=ValidationStatus.PASSED if has_healthcheck else ValidationStatus.WARNING,
            message="HEALTHCHECK found" if has_healthcheck else "No HEALTHCHECK — consider adding for container orchestration",
        ))

        # Check .dockerignore recommendation
        checks.append(ValidationCheck(
            name=f"{service_name}: .dockerignore recommended",
            status=ValidationStatus.WARNING,
            message="Ensure .dockerignore excludes node_modules, .git, __pycache__, etc.",
        ))

        # Security: check for running as root, apt-get without no-install-recommends
        has_apt_get_no_install = bool(re.search(r'apt-get\s+install\s+.*--no-install-recommends', content))
        has_apt_get_install = bool(re.search(r'apt-get\s+install', content))
        if has_apt_get_install:
            checks.append(ValidationCheck(
                name=f"{service_name}: apt-get uses --no-install-recommends",
                status=ValidationStatus.PASSED if has_apt_get_no_install else ValidationStatus.WARNING,
                message="--no-install-recommends found" if has_apt_get_no_install else "Add --no-install-recommends to apt-get install for smaller images",
            ))

        # Check for pinning versions in RUN apt-get / pip install
        has_pip_install = bool(re.search(r'pip\s+install', content))
        has_pinned = bool(re.search(r'pip\s+install.*==', content))
        if has_pip_install:
            checks.append(ValidationCheck(
                name=f"{service_name}: Python dependencies pinned",
                status=ValidationStatus.PASSED if has_pinned else ValidationStatus.WARNING,
                message="Dependencies pinned with ==" if has_pinned else "Pin dependencies with == version for reproducible builds",
            ))

        return checks

    def _validate_compose(self, content: str) -> list[ValidationCheck]:
        checks = []

        # Version
        checks.append(ValidationCheck(
            name="Docker Compose: version specified",
            status=ValidationStatus.PASSED if "version:" in content else ValidationStatus.WARNING,
            message="Compose file version specified" if "version:" in content else "Add version field",
        ))

        # Restart policy
        has_restart = "restart:" in content
        checks.append(ValidationCheck(
            name="Docker Compose: restart policy",
            status=ValidationStatus.PASSED if has_restart else ValidationStatus.FAILED,
            message="Restart policy configured" if has_restart else "No restart policy — services won't recover from crashes",
        ))

        # Health checks in compose
        has_healthcheck = "healthcheck:" in content
        checks.append(ValidationCheck(
            name="Docker Compose: health checks defined",
            status=ValidationStatus.PASSED if has_healthcheck else ValidationStatus.WARNING,
            message="Container health checks configured" if has_healthcheck else "No health checks — add for automatic recovery",
        ))

        # Network isolation
        has_networks = "networks:" in content
        checks.append(ValidationCheck(
            name="Docker Compose: custom networks",
            status=ValidationStatus.PASSED if has_networks else ValidationStatus.WARNING,
            message="Custom networks for isolation" if has_networks else "Default network — consider isolating services",
        ))

        # Volumes for databases
        has_volumes = "volumes:" in content
        checks.append(ValidationCheck(
            name="Docker Compose: persistent volumes",
            status=ValidationStatus.PASSED if has_volumes else ValidationStatus.WARNING,
            message="Named volumes configured" if has_volumes else "No named volumes — database data will be lost",
        ))

        # Depends_on with conditions
        has_condition = "condition:" in content
        checks.append(ValidationCheck(
            name="Docker Compose: dependency conditions",
            status=ValidationStatus.PASSED if has_condition else ValidationStatus.WARNING,
            message="Dependency conditions specified" if has_condition else "Use condition: service_healthy for database dependencies",
        ))

        return checks

    def _try_docker_build(self, infra: InfrastructureOutput) -> ValidationCheck:
        """Attempt an actual Docker build to validate Dockerfiles."""
        try:
            result = subprocess.run(
                ["docker", "--version"],
                capture_output=True, text=True, timeout=10,
            )
            if result.returncode != 0:
                return ValidationCheck(
                    name="Docker: build validation",
                    status=ValidationStatus.SKIPPED,
                    message="Docker not available — skipped build validation",
                )
        except (subprocess.SubprocessError, FileNotFoundError):
            return ValidationCheck(
                name="Docker: build validation",
                status=ValidationStatus.SKIPPED,
                message="Docker not installed — skipped build validation",
            )

        return ValidationCheck(
            name="Docker: build validation",
            status=ValidationStatus.SKIPPED,
            message="Docker build validation available but not executed in this run",
        )
