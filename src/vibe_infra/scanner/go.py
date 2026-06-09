"""Go scanner — detects Go projects and frameworks."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from vibe_infra.models.project import (
    DependencyInfo,
    FrameworkInfo,
    ProjectBlueprint,
    ProjectType,
    RuntimeInfo,
    EnvironmentVariable,
    DatabaseInfo,
)
from vibe_infra.scanner.base import BaseScanner


GO_FRAMEWORK_HINTS: dict[str, dict[str, str]] = {
    "gin": {"name": "gin", "category": "backend", "build_tool": "go", "entry_point": "main.go"},
    "echo": {"name": "echo", "category": "backend", "build_tool": "go", "entry_point": "main.go"},
    "fiber": {"name": "fiber", "category": "backend", "build_tool": "go", "entry_point": "main.go"},
    "chi": {"name": "chi", "category": "backend", "build_tool": "go", "entry_point": "main.go"},
    "mux": {"name": "gorilla/mux", "category": "backend", "build_tool": "go", "entry_point": "main.go"},
    "gorm": {"name": "gorm", "category": "orm", "build_tool": "go"},
    "sqlx": {"name": "sqlx", "category": "orm", "build_tool": "go"},
}

GO_DB_HINTS: dict[str, str] = {
    "pq": "postgresql",
    "mysql": "mysql",
    "mongo": "mongodb",
    "redis": "redis",
    "sqlite3": "sqlite",
    "pgx": "postgresql",
    "libpq": "postgresql",
}


class GoScanner(BaseScanner):
    LANGUAGE = "go"
    FILE_PATTERNS = ["go.mod", "go.sum"]
    FRAMEWORK_HINTS = GO_FRAMEWORK_HINTS

    def can_scan(self) -> bool:
        return self._file_exists("go.mod")

    def scan(self) -> ProjectBlueprint:
        blueprint = ProjectBlueprint(
            project_name=self._extract_project_name(),
            scan_path=str(self.root),
        )

        go_mod = self._parse_go_mod()
        if not go_mod:
            return blueprint

        blueprint.runtime = RuntimeInfo(
            language="go",
            runtime_version=self._detect_go_version(),
            package_manager="go",
            runtime="go",
        )

        all_deps: dict[str, str] = go_mod.get("direct", {})
        all_deps.update(go_mod.get("indirect", {}))

        for match in self._detect_frameworks_from_deps(all_deps, GO_FRAMEWORK_HINTS):
            blueprint.frameworks.append(FrameworkInfo(**match))

        for dep_name in all_deps:
            lower = dep_name.lower()
            for hint, engine in GO_DB_HINTS.items():
                if hint in lower:
                    blueprint.databases.append(DatabaseInfo(engine=engine))

        self._detect_env_vars(blueprint)

        blueprint.project_type = self._detect_project_type(blueprint)
        blueprint.dockerfile_exists = self._file_exists("Dockerfile")
        blueprint.compose_exists = self._file_exists("docker-compose.yml", "docker-compose.yaml")
        blueprint.cicd_exists = self._file_exists(".github/workflows", ".gitlab-ci.yml")

        for pattern in ["go.mod", "go.sum", "Dockerfile", ".env.example"]:
            if self._file_exists(pattern):
                blueprint.detected_files[pattern] = "go module"

        blueprint.confidence = 0.85 if blueprint.frameworks else 0.5
        return blueprint

    def _parse_go_mod(self) -> dict[str, dict[str, str]] | None:
        content = self._read_file("go.mod")
        if not content:
            return None

        direct: dict[str, str] = {}
        indirect: dict[str, str] = {}
        in_require = False
        is_indirect_block = False

        for line in content.splitlines():
            line = line.strip()
            if line.startswith("require ("):
                in_require = True
                is_indirect_block = True
                continue
            if line.startswith("require "):
                in_require = True
                is_indirect_block = False
                line = line[len("require "):]
            if line == ")":
                in_require = False
                continue
            if line.startswith("//") or not line:
                continue

            match = re.match(r"^\s*([^\s]+)\s+(v[^\s]+)", line)
            if match:
                dep = match.group(1)
                ver = match.group(2)
                if "// indirect" in line:
                    indirect[dep] = ver
                else:
                    direct[dep] = ver

        return {"direct": direct, "indirect": indirect}

    def _extract_project_name(self) -> str:
        content = self._read_file("go.mod")
        if content:
            match = re.search(r"^module\s+(.+)$", content, re.MULTILINE)
            if match:
                module = match.group(1).strip()
                return module.split("/")[-1]
        return self.root.name

    def _detect_go_version(self) -> str:
        content = self._read_file("go.mod")
        if content:
            match = re.search(r"go\s+(\d+\.\d+(?:\.\d+)?)", content)
            if match:
                return match.group(1)
        return "1.22"

    def _detect_env_vars(self, blueprint: ProjectBlueprint) -> None:
        content = self._read_file(".env.example") or self._read_file(".env")
        if not content:
            return
        for line in content.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, _, default = line.partition("=")
                key = key.strip()
                default = default.strip().strip("'\"")
                is_secret = any(
                    kw in key.lower()
                    for kw in ["secret", "password", "key", "token", "api_key", "private"]
                )
                blueprint.env_vars.append(EnvironmentVariable(
                    name=key, required=True, default=default or None, secret=is_secret,
                ))
