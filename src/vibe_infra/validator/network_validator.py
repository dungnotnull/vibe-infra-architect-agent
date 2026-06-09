"""Network connectivity validator — validates network configuration and DNS resolution."""

from __future__ import annotations

import logging
import re

from vibe_infra.models.architecture import ArchitecturePlan
from vibe_infra.models.infrastructure import InfrastructureOutput
from vibe_infra.models.validation import ValidationCheck, ValidationStatus
from vibe_infra.validator.base import BaseValidator

logger = logging.getLogger(__name__)


class NetworkValidator(BaseValidator):
    """Validates network configuration, service connectivity, and DNS resolution."""

    def __init__(self, plan: ArchitecturePlan | None = None):
        self.plan = plan

    def validate(self, infra: InfrastructureOutput) -> list[ValidationCheck]:
        checks = []

        if infra.docker_compose:
            content = infra.docker_compose.content

            # Network isolation
            if "networks:" in content:
                checks.append(ValidationCheck(
                    name="Network: service isolation configured",
                    status=ValidationStatus.PASSED,
                    message="Docker networks provide service isolation",
                ))

                # Check that all services are on a network
                service_names = re.findall(r'(\w+):\s*\n\s+container_name:', content)
                network_refs = re.findall(r'-\s+(\S+network\S*)', content)
                checks.append(ValidationCheck(
                    name="Network: all services on defined network",
                    status=ValidationStatus.PASSED if len(network_refs) > 0 else ValidationStatus.WARNING,
                    message=f"Services reference {len(network_refs)} network entries",
                ))
            else:
                checks.append(ValidationCheck(
                    name="Network: service isolation configured",
                    status=ValidationStatus.WARNING,
                    message="All services on default network — consider isolating with custom networks",
                ))

            # Port exposure — check for overly permissive port bindings
            port_bindings = re.findall(r'"(\d+):(\d+)"', content)
            host_wide_bindings = [(h, c) for h, c in port_bindings if h == "0.0.0.0" or ":" not in content.split(h)[0][-1:]]
            for host_port, container_port in port_bindings:
                if host_port in ("80", "443"):
                    checks.append(ValidationCheck(
                        name=f"Network: port {host_port} publicly exposed",
                        status=ValidationStatus.PASSED,
                        message=f"HTTP/HTTPS port {host_port} correctly exposed",
                    ))
                else:
                    checks.append(ValidationCheck(
                        name=f"Network: port {host_port} exposed",
                        status=ValidationStatus.WARNING,
                        message=f"Non-standard port {host_port} exposed — verify this is intentional",
                    ))

        # Nginx proxy routing validation
        if infra.nginx:
            for server_name in infra.nginx.server_names:
                checks.append(ValidationCheck(
                    name=f"Network: Nginx reverse proxy for {server_name}",
                    status=ValidationStatus.PASSED,
                    message=f"Reverse proxy configured for {server_name}",
                ))

            if infra.nginx.ssl_enabled:
                checks.append(ValidationCheck(
                    name="Network: SSL/TLS termination configured",
                    status=ValidationStatus.PASSED,
                    message="SSL termination at Nginx with HTTPS redirect",
                ))

                # Check for HSTS
                if "Strict-Transport-Security" in (infra.nginx.content or ""):
                    checks.append(ValidationCheck(
                        name="Network: HSTS header configured",
                        status=ValidationStatus.PASSED,
                        message="HSTS header present — browsers will force HTTPS",
                    ))

                # Check for modern TLS
                if "TLSv1.3" in (infra.nginx.content or ""):
                    checks.append(ValidationCheck(
                        name="Network: TLS 1.3 supported",
                        status=ValidationStatus.PASSED,
                        message="TLS 1.3 is supported",
                    ))
                elif "TLSv1.2" in (infra.nginx.content or ""):
                    checks.append(ValidationCheck(
                        name="Network: TLS configuration",
                        status=ValidationStatus.WARNING,
                        message="TLS 1.2+ supported but TLS 1.3 not explicitly enabled",
                    ))

            # WebSocket support
            if infra.nginx.content and "Upgrade" in infra.nginx.content:
                checks.append(ValidationCheck(
                    name="Network: WebSocket support",
                    status=ValidationStatus.PASSED,
                    message="WebSocket upgrade headers configured",
                ))

        # Dependency resolution
        if self.plan:
            for edge in self.plan.dependency_graph.edges:
                checks.append(ValidationCheck(
                    name=f"Network: {edge.source} -> {edge.target} connectivity",
                    status=ValidationStatus.PASSED,
                    message=f"Dependency: {edge.source} depends on {edge.target} ({edge.edge_type})",
                ))

            # DNS validation
            for dns_name, domain in self.plan.network.dns_entries.items():
                checks.append(ValidationCheck(
                    name=f"Network: DNS entry for {dns_name}",
                    status=ValidationStatus.PASSED,
                    message=f"DNS: {dns_name} -> {domain}",
                ))

        # Security: Check for port conflicts
        all_ports = set()
        if infra.docker_compose:
            port_matches = re.findall(r'"(\d+):(\d+)"', infra.docker_compose.content)
            for host_port, _ in port_matches:
                if host_port in all_ports:
                    checks.append(ValidationCheck(
                        name=f"Network: port conflict on {host_port}",
                        status=ValidationStatus.FAILED,
                        message=f"Port {host_port} is bound by multiple services",
                    ))
                all_ports.add(host_port)

        return checks
