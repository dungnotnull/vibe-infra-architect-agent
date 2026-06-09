"""Infrastructure output models — the output of Layer 3 (Infrastructure Generator)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class DockerfileSpec(BaseModel):
    """Generated Dockerfile specification."""

    service_name: str
    dockerfile_path: str | None = None
    content: str = Field(description="Full Dockerfile content")
    base_image: str = ""
    exposed_ports: list[int] = Field(default_factory=list)
    build_stage: str | None = None
    healthcheck: str | None = None


class DockerComposeSpec(BaseModel):
    """Generated Docker Compose specification."""

    content: str = Field(description="Full docker-compose.yml content")
    services: list[str] = Field(default_factory=list, description="Service names in compose")
    networks: list[str] = Field(default_factory=list)
    volumes: list[str] = Field(default_factory=list)
    version: str = "3.9"


class NginxSpec(BaseModel):
    """Generated Nginx configuration."""

    content: str = Field(description="Full nginx.conf content")
    server_names: list[str] = Field(default_factory=list)
    upstreams: dict[str, list[str]] = Field(default_factory=dict)
    ssl_enabled: bool = False
    rate_limiting: bool = False


class CICDSpec(BaseModel):
    """Generated CI/CD pipeline specification."""

    platform: str = Field(description="github_actions | gitlab_ci | jenkins | circleci")
    content: str = Field(description="Full pipeline YAML content")
    stages: list[str] = Field(default_factory=list)
    triggers: list[str] = Field(default_factory=list, description="push, pr, schedule, …")


class TerraformSpec(BaseModel):
    """Generated Terraform IaC specification."""

    content: str = Field(description="Full main.tf content")
    provider: str = Field(description="aws | gcp | azure")
    resources: list[str] = Field(default_factory=list)
    variables: dict[str, str] = Field(default_factory=dict)
    outputs: dict[str, str] = Field(default_factory=dict)


class AnsibleSpec(BaseModel):
    """Generated Ansible playbook specification."""

    content: str = Field(description="Full playbook YAML content")
    plays: list[str] = Field(default_factory=list)
    roles: list[str] = Field(default_factory=list)


class InfrastructureOutput(BaseModel):
    """Complete infrastructure generation output — Layer 3 result."""

    dockerfiles: list[DockerfileSpec] = Field(default_factory=list)
    docker_compose: DockerComposeSpec | None = None
    nginx: NginxSpec | None = None
    cicd: CICDSpec | None = None
    terraform: TerraformSpec | None = None
    ansible: AnsibleSpec | None = None

    # Raw file map for output
    files: dict[str, str] = Field(
        default_factory=dict,
        description="filename → content, for all generated files",
    )

    def add_file(self, path: str, content: str) -> None:
        """Register a generated file."""
        self.files[path] = content

    class Config:
        extra = "allow"
