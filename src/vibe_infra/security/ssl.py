"""SSL/TLS configuration generator."""

from __future__ import annotations

from vibe_infra.models.security import SSLConfig


def generate_ssl_config(domains: list[str], staging: bool = False) -> SSLConfig:
    """Generate SSL configuration with Let's Encrypt defaults."""
    return SSLConfig(
        enabled=True,
        provider="letsencrypt",
        domains=domains,
        certificate_type="dv",
        auto_renewal=True,
        min_tls_version="1.2",
    )
