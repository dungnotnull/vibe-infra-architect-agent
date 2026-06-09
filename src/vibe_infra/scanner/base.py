"""Base scanner interface — all scanners inherit from this."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from vibe_infra.models.project import ProjectBlueprint, ProjectType


class BaseScanner(ABC):
    """Abstract base class for all repository scanners.

    Each scanner handles a specific language / ecosystem.
    The ScannerComposer orchestrates multiple scanners.
    """

    # Subclasses should override these
    LANGUAGE: str = "unknown"
    FILE_PATTERNS: list[str] = []
    FRAMEWORK_HINTS: dict[str, dict[str, str]] = {}
    """Map of filename → {framework_name, category, entry_point}"""

    def __init__(self, root: Path) -> None:
        self.root = root

    @abstractmethod
    def can_scan(self) -> bool:
        """Return True if this scanner is applicable to the project."""
        ...

    @abstractmethod
    def scan(self) -> ProjectBlueprint:
        """Scan the repository and return a ProjectBlueprint."""
        ...

    # ── Shared helpers ──────────────────────────────────────────────

    def _file_exists(self, *relative_paths: str) -> bool:
        """Check if any of the given files exist."""
        for p in relative_paths:
            if (self.root / p).exists():
                return True
        return False

    def _read_file(self, relative_path: str) -> str | None:
        """Read a text file, return None if missing."""
        full = self.root / relative_path
        if full.exists():
            try:
                return full.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                return None
        return None

    def _detect_frameworks_from_deps(
        self,
        deps: dict[str, str],
        hints: dict[str, dict[str, str]],
    ) -> list[dict[str, Any]]:
        """Match dependency names against framework hints."""
        found: list[dict[str, Any]] = []
        for dep_name, dep_version in deps.items():
            lower = dep_name.lower()
            for hint_pattern, info in hints.items():
                if hint_pattern in lower:
                    found.append({
                        "name": info.get("name", dep_name),
                        "version": dep_version if dep_version else None,
                        "category": info.get("category", "unknown"),
                        "entry_point": info.get("entry_point"),
                        "build_tool": info.get("build_tool"),
                    })
        return found

    def _detect_project_type(self, blueprint: ProjectBlueprint) -> ProjectType:
        """Infer the overall project type from detected frameworks."""
        categories = {f.category for f in blueprint.frameworks}
        if "frontend" in categories and "backend" in categories:
            return ProjectType.FULLSTACK
        if "frontend" in categories:
            return ProjectType.FRONTEND
        if "backend" in categories:
            return ProjectType.BACKEND
        if len(blueprint.services) > 1:
            return ProjectType.MONOREPO
        return ProjectType.UNKNOWN
