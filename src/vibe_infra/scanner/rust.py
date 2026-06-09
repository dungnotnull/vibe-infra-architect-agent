"""Rust scanner — detects Rust projects and frameworks."""

from __future__ import annotations

import re
from pathlib import Path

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


RUST_FRAMEWORK_HINTS: dict[str, dict[str, str]] = {
    "actix": {"name": "actix-web", "category": "backend", "build_tool": "cargo", "entry_point": "src/main.rs"},
    "rocket": {"name": "rocket", "category": "backend", "build_tool": "cargo", "entry_point": "src/main.rs"},
    "axum": {"name": "axum", "category": "backend", "build_tool": "cargo", "entry_point": "src/main.rs"},
    "warp": {"name": "warp", "category": "backend", "build_tool": "cargo", "entry_point": "src/main.rs"},
    "tide": {"name": "tide", "category": "backend", "build_tool": "cargo", "entry_point": "src/main.rs"},
    "diesel": {"name": "diesel", "category": "orm", "build_tool": "cargo"},
    "sqlx": {"name": "sqlx", "category": "orm", "build_tool": "cargo"},
    "sea-orm": {"name": "sea-orm", "category": "orm", "build_tool": "cargo"},
}

RUST_DB_HINTS: dict[str, str] = {
    "diesel": "postgresql",
    "sqlx": "postgresql",
    "redis": "redis",
    "mongodb": "mongodb",
    "rusqlite": "sqlite",
}


class RustScanner(BaseScanner):
    LANGUAGE = "rust"
    FILE_PATTERNS = ["Cargo.toml", "Cargo.lock"]
    FRAMEWORK_HINTS = RUST_FRAMEWORK_HINTS

    def can_scan(self) -> bool:
        return self._file_exists("Cargo.toml")

    def scan(self) -> ProjectBlueprint:
        blueprint = ProjectBlueprint(
            project_name=self._extract_project_name(),
            scan_path=str(self.root),
        )

        deps = self._parse_cargo_toml()

        blueprint.runtime = RuntimeInfo(
            language="rust",
            runtime_version=self._detect_rust_version(),
            package_manager="cargo",
            runtime="rust",
        )

        for match in self._detect_frameworks_from_deps(deps, RUST_FRAMEWORK_HINTS):
            blueprint.frameworks.append(FrameworkInfo(**match))

        for dep_name in deps:
            lower = dep_name.lower()
            for hint, engine in RUST_DB_HINTS.items():
                if hint in lower:
                    blueprint.databases.append(DatabaseInfo(engine=engine))

        self._detect_env_vars(blueprint)

        blueprint.project_type = self._detect_project_type(blueprint)
        blueprint.dockerfile_exists = self._file_exists("Dockerfile")
        blueprint.compose_exists = self._file_exists("docker-compose.yml", "docker-compose.yaml")
        blueprint.cicd_exists = self._file_exists(".github/workflows")

        for pattern in ["Cargo.toml", "Cargo.lock", "Dockerfile"]:
            if self._file_exists(pattern):
                blueprint.detected_files[pattern] = "rust manifest"

        blueprint.confidence = 0.85 if blueprint.frameworks else 0.5
        return blueprint

    def _parse_cargo_toml(self) -> dict[str, str]:
        content = self._read_file("Cargo.toml")
        if not content:
            return {}

        deps: dict[str, str] = {}
        in_deps = False
        for line in content.splitlines():
            stripped = line.strip()
            if stripped == "[dependencies]" or stripped == "[dev-dependencies]":
                in_deps = True
                continue
            if stripped.startswith("[") and in_deps:
                in_deps = False
                continue
            if in_deps and "=" in stripped:
                match = re.match(r'^([a-zA-Z0-9_-]+)\s*=\s*"([^"]*)"', stripped)
                if match:
                    deps[match.group(1)] = match.group(2)
                else:
                    match = re.match(r'^([a-zA-Z0-9_-]+)\s*=\s*\{', stripped)
                    if match:
                        deps[match.group(1)] = "*"
        return deps

    def _extract_project_name(self) -> str:
        content = self._read_file("Cargo.toml")
        if content:
            match = re.search(r'^name\s*=\s*"([^"]+)"', content, re.MULTILINE)
            if match:
                return match.group(1)
        return self.root.name

    def _detect_rust_version(self) -> str:
        content = self._read_file("rust-toolchain.toml")
        if content:
            match = re.search(r'channel\s*=\s*"(\d+\.\d+(?:\.\d+)?)"', content)
            if match:
                return match.group(1)
        return "1.77"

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
