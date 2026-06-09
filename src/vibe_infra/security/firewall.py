"""Firewall rules generator."""

from __future__ import annotations

from vibe_infra.models.security import FirewallConfig
from vibe_infra.models.service import ServiceType


def generate_firewall_config(plan, infra=None) -> FirewallConfig:
    """Generate firewall configuration based on the architecture."""
    # Collect ports from services
    allowed_ports = [80, 443]  # Always allow HTTP/HTTPS

    for name, svc in plan.service_map.services.items():
        if svc.service_type == ServiceType.DATABASE:
            if svc.port:
                # DB ports only for internal access, not public
                pass
        elif svc.port:
            if svc.port not in allowed_ports and svc.port not in (80, 443):
                # Non-standard ports: add SSH range or specific
                pass

    # Always include SSH
    if 22 not in allowed_ports:
        allowed_ports.append(22)

    return FirewallConfig(
        enabled=True,
        default_policy="deny",
        allowed_ports=allowed_ports,
        allowed_ips=[],
        rate_limiting=True,
        rate_limit_requests=100,
        rate_limit_window="1m",
    )


def generate_ufw_rules(firewall: FirewallConfig) -> str:
    """Generate UFW rules script."""
    lines = ["#!/bin/bash", "# UFW Firewall Rules", ""]
    lines.append(f"# Default policy: {firewall.default_policy}")
    lines.append("ufw default deny incoming")
    lines.append("ufw default allow outgoing")
    lines.append("")

    for port in firewall.allowed_ports:
        lines.append(f"ufw allow {port}/tcp")

    lines.append("")
    lines.append("# Enable firewall")
    lines.append("ufw --force enable")
    lines.append("")

    if firewall.rate_limiting:
        lines.append("# Rate limiting is handled at application/nginx level")

    lines.append("ufw status verbose")

    return "\n".join(lines) + "\n"
