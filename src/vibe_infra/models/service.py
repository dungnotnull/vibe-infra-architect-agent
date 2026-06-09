"""Service models — the output of Layer 2 (Architecture Planner)."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ServiceType(str, Enum):
    WEB_APP = "web_app"
    API = "api"
    WORKER = "worker"
    CRON = "cron"
    DATABASE = "database"
    CACHE = "cache"
    MESSAGE_QUEUE = "message_queue"
    REVERSE_PROXY = "reverse_proxy"
    STATIC_SITE = "static_site"
    MICROSERVICE = "microservice"


class ServiceDependency(BaseModel):
    """A dependency edge from one service to another."""

    target_service: str
    dependency_type: str = Field(description="network | data | configuration")
    required: bool = True
    port: int | None = None
    protocol: str = "http"


class Service(BaseModel):
    """A single deployable service in the architecture."""

    name: str
    service_type: ServiceType
    framework: str | None = None
    language: str | None = None
    runtime_version: str | None = None

    # Networking
    port: int | None = None
    internal_port: int | None = None
    health_check_path: str = "/health"

    # Resources
    cpu_request: str = "100m"
    cpu_limit: str = "500m"
    memory_request: str = "128Mi"
    memory_limit: str = "512Mi"

    # Dependencies
    depends_on: list[ServiceDependency] = Field(default_factory=list)

    # Build
    dockerfile_path: str | None = None
    build_context: str = "."
    build_args: dict[str, str] = Field(default_factory=dict)

    # Environment
    env_vars: dict[str, str] = Field(default_factory=dict)
    secrets: list[str] = Field(default_factory=list)

    # Scaling
    min_replicas: int = 1
    max_replicas: int = 3
    sticky_sessions: bool = False

    class Config:
        extra = "allow"


class ServiceMap(BaseModel):
    """Complete service map — the topology of all services."""

    services: dict[str, Service] = Field(
        default_factory=dict,
        description="service_name → Service",
    )
    external_connections: list[ServiceDependency] = Field(
        default_factory=dict,
        description="Connections to external services (SaaS, APIs)",
    )

    def add_service(self, service: Service) -> None:
        self.services[service.name] = service

    def get_service(self, name: str) -> Service | None:
        return self.services.get(name)
