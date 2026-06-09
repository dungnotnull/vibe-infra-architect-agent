"""Security output models — the output of Layer 4 (Security Engine)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class SSLConfig(BaseModel):
    """SSL/TLS configuration."""

    enabled: bool = True
    provider: str = "letsencrypt"
    domains: list[str] = Field(default_factory=list)
    certificate_type: str = "dv"
    auto_renewal: bool = True
    min_tls_version: str = "1.2"


class SecretsConfig(BaseModel):
    """Secrets management configuration."""

    provider: str = Field(default="docker_secrets", description="docker_secrets | vault | aws_secrets | gcp_secret_manager")
    secrets: list[str] = Field(default_factory=list, description="Secret names to be stored")
    env_injection: bool = True
    rotation_policy: str = "manual"


class FirewallConfig(BaseModel):
    """Firewall rules configuration."""

    enabled: bool = True
    default_policy: str = "deny"
    allowed_ports: list[int] = Field(default_factory=lambda: [80, 443])
    allowed_ips: list[str] = Field(default_factory=list)
    rate_limiting: bool = True
    rate_limit_requests: int = 100
    rate_limit_window: str = "1m"


class SecurityChecklist(BaseModel):
    """Security checklist with pass/fail items."""

    items: list[dict[str, Any]] = Field(
        default_factory=list,
        description="List of {check, status, severity, detail}",
    )

    def add_check(
        self,
        check: str,
        status: str,
        severity: str = "info",
        detail: str = "",
    ) -> None:
        self.items.append({
            "check": check,
            "status": status,
            "severity": severity,
            "detail": detail,
        })


class SecurityOutput(BaseModel):
    """Complete security configuration — Layer 4 result."""

    ssl: SSLConfig = Field(default_factory=SSLConfig)
    secrets: SecretsConfig = Field(default_factory=SecretsConfig)
    firewall: FirewallConfig = Field(default_factory=FirewallConfig)
    checklist: SecurityChecklist = Field(default_factory=SecurityChecklist)

    # Generated files
    files: dict[str, str] = Field(default_factory=dict)

    def add_file(self, path: str, content: str) -> None:
        self.files[path] = content

    class Config:
        extra = "allow"

