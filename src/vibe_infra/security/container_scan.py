"""Container security scanner — generates Dockerfile and dependency security checks."""

from __future__ import annotations

import re
from vibe_infra.models.infrastructure import InfrastructureOutput
from vibe_infra.models.validation import ValidationCheck, ValidationStatus


class ContainerSecurityScanner:
    """Scans generated Dockerfiles and infrastructure configs for security issues."""

    CRITICAL_PATTERNS = [
        (r'RUN\s+.*curl.*\|\s*sh', "Pipe curl to shell — potential code injection"),
        (r'RUN\s+.*wget.*\|\s*sh', "Pipe wget to shell — potential code injection"),
        (r'ADD\s+https?://', "ADD from remote URL — use COPY + curl for better caching and verification"),
        (r'--privileged', "Privileged container — grants full host access"),
        (r'chmod\s+777', "World-writable permissions — security risk"),
    ]

    HIGH_PATTERNS = [
        (r'RUN\s+.*apt-get\s+install\s+(?!.*--no-install-recommends)', "apt-get install without --no-install-recommends"),
        (r'RUN\s+.*pip\s+install\s+(?!.*requirements\.txt)(?!.*==)', "pip install without version pinning"),
        (r'FROM\s+\S+:(?!latest)\S*\s*$', "No specific base image tag — use specific version tags"),
        (r'EXPOSE\s+22\b', "SSH port exposed — should not be exposed in containers"),
        (r'EXPOSE\s+3306\b', "MySQL port exposed — database should not be publicly accessible"),
        (r'EXPOSE\s+5432\b', "PostgreSQL port exposed — database should not be publicly accessible"),
    ]

    MEDIUM_PATTERNS = [
        (r'FROM\s+\S+:latest', "Using :latest tag — use specific version for reproducibility"),
        (r'RUN\s+.*sudo\s+', "Using sudo in Dockerfile — unnecessary in containers"),
        (r'COPY\s+\.\s+', "COPY . . — use specific paths to reduce attack surface"),
        (r'ENV\s+\w*PASSWORD\w*\s+', "Password in ENV — use Docker secrets instead"),
        (r'ENV\s+\w*SECRET\w*\s+', "Secret in ENV — use Docker secrets instead"),
        (r'ENV\s+\w*KEY\w*\s+', "API key in ENV — use Docker secrets instead"),
    ]

    def scan_dockerfiles(self, infra: InfrastructureOutput) -> list[ValidationCheck]:
        checks = []
        for df in infra.dockerfiles:
            checks.extend(self._scan_content(df.service_name, df.content))
        return checks

    def scan_compose(self, infra: InfrastructureOutput) -> list[ValidationCheck]:
        checks = []
        if infra.docker_compose:
            checks.extend(self._scan_compose_content(infra.docker_compose.content))
        return checks

    def _scan_content(self, service_name: str, content: str) -> list[ValidationCheck]:
        checks = []
        for pattern, message in self.CRITICAL_PATTERNS:
            if re.search(pattern, content, re.MULTILINE):
                checks.append(ValidationCheck(
                    name=f"Security [{service_name}]: {message}",
                    status=ValidationStatus.FAILED,
                    message=message,
                    details={"severity": "critical"},
                ))
        for pattern, message in self.HIGH_PATTERNS:
            if re.search(pattern, content, re.MULTILINE):
                checks.append(ValidationCheck(
                    name=f"Security [{service_name}]: {message}",
                    status=ValidationStatus.FAILED,
                    message=message,
                    details={"severity": "high"},
                ))
        for pattern, message in self.MEDIUM_PATTERNS:
            if re.search(pattern, content, re.MULTILINE):
                checks.append(ValidationCheck(
                    name=f"Security [{service_name}]: {message}",
                    status=ValidationStatus.WARNING,
                    message=message,
                    details={"severity": "medium"},
                ))

        # Positive checks
        if re.search(r'^USER\s+\S+', content, re.MULTILINE):
            checks.append(ValidationCheck(
                name=f"Security [{service_name}]: Non-root user",
                status=ValidationStatus.PASSED,
                message="Container runs as non-root user",
            ))
        if re.search(r'HEALTHCHECK', content, re.MULTILINE):
            checks.append(ValidationCheck(
                name=f"Security [{service_name}]: Health check defined",
                status=ValidationStatus.PASSED,
                message="Health check instruction present",
            ))

        return checks

    def _scan_compose_content(self, content: str) -> list[ValidationCheck]:
        checks = []
        # Check for privileged mode
        if "privileged:" in content and "true" in content:
            checks.append(ValidationCheck(
                name="Security [compose]: privileged containers",
                status=ValidationStatus.FAILED,
                message="Privileged containers detected — grants full host access",
                details={"severity": "critical"},
            ))
        # Check for network host mode
        if "network_mode: host" in content:
            checks.append(ValidationCheck(
                name="Security [compose]: host network mode",
                status=ValidationStatus.WARNING,
                message="Host network mode — containers share host networking",
                details={"severity": "high"},
            ))
        # Check for exposed database ports
        db_ports = ["5432", "3306", "27017", "6379"]
        for port in db_ports:
            if f':"{port}"' in content or f":'{port}'" in content:
                # Check if it's mapping to 0.0.0.0
                if f'"0.0.0.0:{port}' in content or f"'0.0.0.0:{port}" in content:
                    checks.append(ValidationCheck(
                        name=f"Security [compose]: database port {port} publicly exposed",
                        status=ValidationStatus.FAILED,
                        message=f"Database port {port} is publicly accessible",
                        details={"severity": "critical"},
                    ))
        return checks
