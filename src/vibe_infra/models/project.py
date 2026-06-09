"""Project blueprint models — the output of Layer 1 (Repository Intelligence)."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ProjectType(str, Enum):
    FRONTEND = "frontend"
    BACKEND = "backend"
    FULLSTACK = "fullstack"
    MONOREPO = "monorepo"
    MICROSERVICE = "microservice"
    LIBRARY = "library"
    UNKNOWN = "unknown"


class FrameworkInfo(BaseModel):
    """Detected framework and version."""

    name: str = Field(description="Framework name, e.g. next, nest, django")
    version: str | None = Field(default=None, description="Detected version")
    category: str = Field(description="frontend | backend | fullstack | infra")
    build_tool: str | None = Field(default=None, description="npm, yarn, pnpm, pip, maven, gradle, …")
    entry_point: str | None = Field(default=None, description="Main entry file, e.g. src/main.ts")


class RuntimeInfo(BaseModel):
    """Detected runtime environment."""

    language: str = Field(description="python, javascript, typescript, java, go, …")
    runtime_version: str | None = Field(default=None, description="e.g. 3.12, 20, 21")
    package_manager: str | None = Field(default=None, description="pip, npm, yarn, pnpm, maven, …")
    runtime: str | None = Field(default=None, description="node, python, jvm, …")


class DatabaseInfo(BaseModel):
    """Detected database dependency."""

    engine: str = Field(description="postgresql, mysql, mongodb, redis, …")
    version: str | None = Field(default=None)
    role: str = Field(default="primary", description="primary | cache | queue | search")
    managed: bool = Field(default=False, description="True if using a managed cloud service")


class DependencyInfo(BaseModel):
    """Third-party service dependency."""

    name: str = Field(description="e.g. sendgrid, stripe, cloudinary")
    category: str = Field(description="email, payment, storage, auth, …")
    required: bool = Field(default=True)


class EnvironmentVariable(BaseModel):
    """Detected or inferred environment variable."""

    name: str
    description: str = ""
    required: bool = True
    default: str | None = None
    secret: bool = Field(default=False, description="Should be stored in secrets manager")


class ProjectBlueprint(BaseModel):
    """Complete project analysis result — the single source of truth produced by Layer 1."""

    project_type: ProjectType = Field(default=ProjectType.UNKNOWN)
    project_name: str = Field(default="unknown")
    description: str = ""

    # Detection results
    frameworks: list[FrameworkInfo] = Field(default_factory=list)
    runtime: RuntimeInfo | None = None
    databases: list[DatabaseInfo] = Field(default_factory=list)
    dependencies: list[DependencyInfo] = Field(default_factory=list)
    env_vars: list[EnvironmentVariable] = Field(default_factory=list)

    # File-level info
    detected_files: dict[str, str] = Field(
        default_factory=dict,
        description="Map of filename → detected purpose, e.g. {'package.json': 'npm manifest'}",
    )
    dockerfile_exists: bool = False
    compose_exists: bool = False
    cicd_exists: bool = False

    # Monorepo / multi-service
    services: dict[str, "ProjectBlueprint"] = Field(
        default_factory=dict,
        description="For monorepos: service-name → sub-blueprint",
    )

    # Metadata
    scan_path: str = ""
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    warnings: list[str] = Field(default_factory=list)

    class Config:
        extra = "allow"
