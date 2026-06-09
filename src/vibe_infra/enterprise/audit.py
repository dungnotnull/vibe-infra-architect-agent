"""Audit logging — tracks all user actions for compliance and debugging."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from vibe_infra.enterprise.models import AuditLogEntry

logger = logging.getLogger(__name__)


class AuditLogger:
    """Logs all user actions for compliance, debugging, and security review."""

    def __init__(self, log_path: Path | None = None) -> None:
        self._entries: list[AuditLogEntry] = []
        self._log_path = log_path
        if log_path:
            log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(
        self,
        action: str,
        user_id: str = "",
        user_email: str = "",
        resource_type: str = "",
        resource_id: str = "",
        details: dict[str, Any] | None = None,
        ip_address: str = "",
        user_agent: str = "",
        success: bool = True,
        error_message: str | None = None,
    ) -> AuditLogEntry:
        """Log an audit entry."""
        entry = AuditLogEntry(
            user_id=user_id,
            user_email=user_email,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            error_message=error_message,
        )
        self._entries.append(entry)
        self._persist(entry)
        logger.info("Audit: %s by %s on %s/%s — %s",
                     action, user_email, resource_type, resource_id,
                     "success" if success else f"failed: {error_message}")
        return entry

    def get_entries(
        self,
        user_id: str | None = None,
        action: str | None = None,
        resource_type: str | None = None,
        limit: int = 100,
    ) -> list[AuditLogEntry]:
        """Query audit log entries with optional filters."""
        entries = self._entries
        if user_id:
            entries = [e for e in entries if e.user_id == user_id]
        if action:
            entries = [e for e in entries if e.action == action]
        if resource_type:
            entries = [e for e in entries if e.resource_type == resource_type]
        return entries[-limit:]

    def get_stats(self) -> dict[str, Any]:
        """Get audit log statistics."""
        total = len(self._entries)
        by_action: dict[str, int] = {}
        by_user: dict[str, int] = {}
        failures = 0

        for entry in self._entries:
            by_action[entry.action] = by_action.get(entry.action, 0) + 1
            by_user[entry.user_id] = by_user.get(entry.user_id, 0) + 1
            if not entry.success:
                failures += 1

        return {
            "total_entries": total,
            "by_action": by_action,
            "by_user": by_user,
            "failures": failures,
        }

    def _persist(self, entry: AuditLogEntry) -> None:
        """Persist an audit entry to disk."""
        if not self._log_path:
            return
        try:
            with open(self._log_path, "a", encoding="utf-8") as f:
                f.write(entry.model_dump_json() + "\n")
        except Exception as e:
            logger.error("Failed to persist audit log: %s", e)
