"""Enterprise models — RBAC, audit logging, team management."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Role(str, Enum):
    """User roles in the system."""
    ADMIN = "admin"
    EDITOR = "editor"
    VIEWER = "viewer"
    DEPLOYER = "deployer"


class Permission(str, Enum):
    """Granular permissions."""
    PROJECT_READ = "project:read"
    PROJECT_WRITE = "project:write"
    PROJECT_DELETE = "project:delete"
    INFRASTRUCTURE_READ = "infrastructure:read"
    INFRASTRUCTURE_WRITE = "infrastructure:write"
    INFRASTRUCTURE_DEPLOY = "infrastructure:deploy"
    SECURITY_READ = "security:read"
    SECURITY_WRITE = "security:write"
    COST_READ = "cost:read"
    TEAM_MANAGE = "team:manage"
    AUDIT_READ = "audit:read"


ROLE_PERMISSIONS: dict[Role, list[Permission]] = {
    Role.ADMIN: list(Permission),
    Role.EDITOR: [
        Permission.PROJECT_READ, Permission.PROJECT_WRITE,
        Permission.INFRASTRUCTURE_READ, Permission.INFRASTRUCTURE_WRITE,
        Permission.SECURITY_READ, Permission.SECURITY_WRITE,
        Permission.COST_READ,
    ],
    Role.VIEWER: [
        Permission.PROJECT_READ,
        Permission.INFRASTRUCTURE_READ,
        Permission.SECURITY_READ,
        Permission.COST_READ,
    ],
    Role.DEPLOYER: [
        Permission.PROJECT_READ,
        Permission.INFRASTRUCTURE_READ, Permission.INFRASTRUCTURE_WRITE,
        Permission.INFRASTRUCTURE_DEPLOY,
        Permission.SECURITY_READ,
        Permission.COST_READ,
    ],
}


class User(BaseModel):
    """A user in the system."""
    id: str = ""
    email: str = ""
    name: str = ""
    role: Role = Role.VIEWER
    team_id: str | None = None
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    last_login: str | None = None
    active: bool = True


class Team(BaseModel):
    """A team that groups users and projects."""
    id: str = ""
    name: str = ""
    slug: str = ""
    description: str = ""
    members: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class AuditLogEntry(BaseModel):
    """An audit log entry tracking user actions."""
    id: str = ""
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    user_id: str = ""
    user_email: str = ""
    action: str = Field(description="The action performed")
    resource_type: str = Field(description="Type of resource")
    resource_id: str = ""
    details: dict[str, Any] = Field(default_factory=dict)
    ip_address: str = ""
    user_agent: str = ""
    success: bool = True
    error_message: str | None = None


class ProjectAccess(BaseModel):
    """Access control for a project."""
    project_id: str = ""
    team_id: str | None = None
    user_permissions: dict[str, Role] = Field(default_factory=dict)
    public: bool = False


class APIKey(BaseModel):
    """An API key for programmatic access."""
    id: str = ""
    name: str = ""
    key_hash: str = Field(description="SHA256 hash of the API key")
    user_id: str = ""
    role: Role = Role.DEPLOYER
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    expires_at: str | None = None
    last_used_at: str | None = None
    active: bool = True
