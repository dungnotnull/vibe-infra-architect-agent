"""Secrets management configuration generator."""

from __future__ import annotations

from vibe_infra.models.security import SecretsConfig
from vibe_infra.models.project import ProjectBlueprint


def generate_secrets_config(blueprint: ProjectBlueprint, strategy: str = "docker_compose") -> SecretsConfig:
    """Generate secrets management configuration."""
    # Determine provider based on deployment strategy
    provider_map = {
        "single_vm": "docker_secrets",
        "docker_compose": "docker_secrets",
        "kubernetes": "vault",
    }
    provider = provider_map.get(strategy, "docker_secrets")

    # Collect all secret env vars
    secret_names = [v.name for v in blueprint.env_vars if v.secret]
    # Also add database passwords
    for db in blueprint.databases:
        secret_names.append(f"{db.engine.upper()}_PASSWORD")

    return SecretsConfig(
        provider=provider,
        secrets=secret_names,
        env_injection=True,
        rotation_policy="manual",
    )


def generate_env_template(blueprint: ProjectBlueprint) -> str:
    """Generate .env.template file."""
    lines = ["# Environment Variables", "# Copy this file to .env and fill in the values", ""]
    for v in blueprint.env_vars:
        default = v.default or ""
        comment = " # REQUIRED" if v.required else " # optional"
        if v.secret:
            comment += " # SECRET"
        lines.append(f"{v.name}={default}{comment}")

    # Add standard secrets
    lines.extend(["", "# Database secrets"])
    for db in blueprint.databases:
        lines.append(f"{db.engine.upper()}_PASSWORD=changeme  # REQUIRED # SECRET")

    return "\n".join(lines) + "\n"
