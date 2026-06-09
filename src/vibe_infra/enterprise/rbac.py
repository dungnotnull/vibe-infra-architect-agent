"""Role-Based Access Control — permission checking and enforcement."""

from __future__ import annotations

from vibe_infra.enterprise.models import (
    User, Role, Permission, ROLE_PERMISSIONS, ProjectAccess,
)


class RBACManager:
    """Manages role-based access control for the system."""

    def __init__(self) -> None:
        self._project_access: dict[str, ProjectAccess] = {}

    def check_permission(self, user: User, permission: Permission, project_id: str = "") -> bool:
        """Check if a user has a specific permission."""
        # Admins have all permissions
        if user.role == Role.ADMIN:
            return True

        # Get role permissions
        role_perms = ROLE_PERMISSIONS.get(user.role, [])
        if permission in role_perms:
            # Check project-level access if project_id is specified
            if project_id and project_id in self._project_access:
                access = self._project_access[project_id]
                user_role = access.user_permissions.get(user.id)
                if user_role:
                    return permission in ROLE_PERMISSIONS.get(user_role, [])
                if not access.public and user.team_id != access.team_id:
                    return False
            return True

        return False

    def grant_access(self, project_id: str, user_id: str, role: Role, team_id: str | None = None) -> ProjectAccess:
        """Grant a user access to a project with a specific role."""
        if project_id not in self._project_access:
            self._project_access[project_id] = ProjectAccess(
                project_id=project_id,
                team_id=team_id,
            )
        access = self._project_access[project_id]
        access.user_permissions[user_id] = role
        if team_id:
            access.team_id = team_id
        return access

    def revoke_access(self, project_id: str, user_id: str) -> bool:
        """Revoke a user's access to a project."""
        if project_id not in self._project_access:
            return False
        access = self._project_access[project_id]
        if user_id in access.user_permissions:
            del access.user_permissions[user_id]
            return True
        return False

    def get_user_permissions(self, user: User) -> list[Permission]:
        """Get all permissions for a user based on their role."""
        return ROLE_PERMISSIONS.get(user.role, [])

    def get_project_users(self, project_id: str) -> dict[str, Role]:
        """Get all users with access to a project."""
        access = self._project_access.get(project_id)
        if not access:
            return {}
        return dict(access.user_permissions)

    def set_project_public(self, project_id: str, public: bool) -> None:
        """Set whether a project is publicly accessible."""
        if project_id not in self._project_access:
            self._project_access[project_id] = ProjectAccess(project_id=project_id)
        self._project_access[project_id].public = public
