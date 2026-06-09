"""Team management — team creation, membership, and project association."""

from __future__ import annotations

import uuid
from typing import Any

from vibe_infra.enterprise.models import Team, User, Role


class TeamManager:
    """Manages teams, membership, and project associations."""

    def __init__(self) -> None:
        self._teams: dict[str, Team] = {}
        self._users: dict[str, User] = {}

    def create_team(self, name: str, description: str = "") -> Team:
        """Create a new team."""
        team = Team(
            id=str(uuid.uuid4()),
            name=name,
            slug=name.lower().replace(" ", "-"),
            description=description,
        )
        self._teams[team.id] = team
        return team

    def get_team(self, team_id: str) -> Team | None:
        """Get a team by ID."""
        return self._teams.get(team_id)

    def add_member(self, team_id: str, user_id: str) -> bool:
        """Add a user to a team."""
        team = self._teams.get(team_id)
        if not team:
            return False
        if user_id not in team.members:
            team.members.append(user_id)
        # Update user's team_id
        user = self._users.get(user_id)
        if user:
            user.team_id = team_id
        return True

    def remove_member(self, team_id: str, user_id: str) -> bool:
        """Remove a user from a team."""
        team = self._teams.get(team_id)
        if not team:
            return False
        if user_id in team.members:
            team.members.remove(user_id)
        return True

    def add_project(self, team_id: str, project_id: str) -> bool:
        """Associate a project with a team."""
        team = self._teams.get(team_id)
        if not team:
            return False
        if project_id not in team.projects:
            team.projects.append(project_id)
        return True

    def remove_project(self, team_id: str, project_id: str) -> bool:
        """Remove a project from a team."""
        team = self._teams.get(team_id)
        if not team:
            return False
        if project_id in team.projects:
            team.projects.remove(project_id)
        return True

    def list_teams(self) -> list[Team]:
        """List all teams."""
        return list(self._teams.values())

    def get_team_members(self, team_id: str) -> list[User]:
        """Get all members of a team."""
        team = self._teams.get(team_id)
        if not team:
            return []
        return [self._users[uid] for uid in team.members if uid in self._users]

    # User management
    def create_user(self, email: str, name: str, role: Role = Role.VIEWER, team_id: str | None = None) -> User:
        """Create a new user."""
        user = User(
            id=str(uuid.uuid4()),
            email=email,
            name=name,
            role=role,
            team_id=team_id,
        )
        self._users[user.id] = user
        if team_id:
            self.add_member(team_id, user.id)
        return user

    def get_user(self, user_id: str) -> User | None:
        """Get a user by ID."""
        return self._users.get(user_id)

    def find_user_by_email(self, email: str) -> User | None:
        """Find a user by email."""
        for user in self._users.values():
            if user.email == email:
                return user
        return None

    def update_user_role(self, user_id: str, role: Role) -> bool:
        """Update a user's role."""
        user = self._users.get(user_id)
        if user:
            user.role = role
            return True
        return False
