"""Python scanner — detects Python projects and frameworks including CLI/tool frameworks."""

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


PY_FRAMEWORK_HINTS: dict[str, dict[str, str]] = {
    # Web frameworks
    "django": {"name": "django", "category": "backend", "build_tool": "pip", "entry_point": "manage.py"},
    "flask": {"name": "flask", "category": "backend", "build_tool": "pip", "entry_point": "app.py"},
    "fastapi": {"name": "fastapi", "category": "backend", "build_tool": "pip", "entry_point": "main.py"},
    "sanic": {"name": "sanic", "category": "backend", "build_tool": "pip"},
    "starlette": {"name": "starlette", "category": "backend", "build_tool": "pip"},
    "celery": {"name": "celery", "category": "worker", "build_tool": "pip"},
    "scrapy": {"name": "scrapy", "category": "worker", "build_tool": "pip"},
    # CLI frameworks
    "click": {"name": "click", "category": "cli", "build_tool": "pip"},
    "typer": {"name": "typer", "category": "cli", "build_tool": "pip"},
    "argparse": {"name": "argparse", "category": "cli", "build_tool": "pip"},
    # Data / ML
    "pandas": {"name": "pandas", "category": "data", "build_tool": "pip"},
    "numpy": {"name": "numpy", "category": "data", "build_tool": "pip"},
    "scikit-learn": {"name": "scikit-learn", "category": "ml", "build_tool": "pip"},
    "tensorflow": {"name": "tensorflow", "category": "ml", "build_tool": "pip"},
    "torch": {"name": "pytorch", "category": "ml", "build_tool": "pip"},
    # Data validation / settings
    "pydantic": {"name": "pydantic", "category": "data", "build_tool": "pip"},
    # Rich TUI
    "rich": {"name": "rich", "category": "cli", "build_tool": "pip"},
    "textual": {"name": "textual", "category": "cli", "build_tool": "pip"},
}

DB_HINTS: dict[str, str] = {
    "psycopg2": "postgresql",
    "psycopg": "postgresql",
    "mysqlclient": "mysql",
    "pymysql": "mysql",
    "pymongo": "mongodb",
    "redis": "redis",
    "aioredis": "redis",
    "sqlite3": "sqlite",
    "sqlalchemy": "postgresql",
    "databases": "postgresql",
}


class PythonScanner(BaseScanner):
    LANGUAGE = "python"
    FILE_PATTERNS = ["requirements.txt", "pyproject.toml", "Pipfile", "setup.py", "setup.cfg"]

    def can_scan(self) -> bool:
        return self._file_exists(
            "requirements.txt", "pyproject.toml", "Pipfile",
            "setup.py", "setup.cfg",
        )

    def scan(self) -> ProjectBlueprint:
        blueprint = ProjectBlueprint(
            project_name=self._extract_project_name(),
            scan_path=str(self.root),
        )

        deps = self._parse_dependencies()

        # Runtime
        blueprint.runtime = RuntimeInfo(
            language="python",
            runtime_version=self._detect_python_version(),
            package_manager=self._detect_package_manager(),
            runtime="python",
        )

        # Frameworks
        for match in self._detect_frameworks_from_deps(deps, PY_FRAMEWORK_HINTS):
            blueprint.frameworks.append(FrameworkInfo(**match))

        # If no framework detected, mark as CLI/tool project
        if not blueprint.frameworks:
            # Still a valid Python project — mark as CLI/tool
            if blueprint.runtime.package_manager:
                blueprint.frameworks.append(FrameworkInfo(
                    name="python",
                    category="cli",
                    build_tool=blueprint.runtime.package_manager,
                    entry_point=self._find_entry_point(),
                ))

        # Databases
        for dep_name in deps:
            lower = dep_name.lower()
            for hint, engine in DB_HINTS.items():
                if hint in lower:
                    blueprint.databases.append(DatabaseInfo(engine=engine))

        # Environment variables
        self._detect_env_vars(blueprint)

        # Project type
        blueprint.project_type = self._detect_project_type(blueprint)

        # Existing infra
        blueprint.dockerfile_exists = self._file_exists("Dockerfile")
        blueprint.compose_exists = self._file_exists("docker-compose.yml", "docker-compose.yaml")
        blueprint.cicd_exists = self._file_exists(".github/workflows", ".gitlab-ci.yml")

        # Detected files
        for pattern in self.FILE_PATTERNS:
            if self._file_exists(pattern):
                blueprint.detected_files[pattern] = "python config"

        blueprint.confidence = 0.9 if blueprint.frameworks else 0.5
        return blueprint

    def _parse_dependencies(self) -> dict[str, str]:
        """Parse requirements.txt and pyproject.toml into {name: version}."""
        deps: dict[str, str] = {}

        # requirements.txt
        content = self._read_file("requirements.txt")
        if content:
            for line in content.splitlines():
                line = line.strip()
                if not line or line.startswith("#") or line.startswith("-"):
                    continue
                match = re.match(r"^([a-zA-Z0-9_\-]+)\s*([><=!~]+.*)?$", line)
                if match:
                    name = match.group(1).lower()
                    version = match.group(2) or ""
                    deps[name] = version

        # pyproject.toml — also read [project.dependencies]
        content = self._read_file("pyproject.toml")
        if content:
            in_deps = False
            for line in content.splitlines():
                stripped = line.strip()
                if stripped in ("[project.dependencies]", "[project.optional-dependencies]"):
                    in_deps = True
                    continue
                if stripped.startswith("[") and "depend" not in stripped.lower():
                    in_deps = False
                    continue
                if in_deps and "=" in stripped:
                    # Handle: "click>=8.1" or click = ">=8.1"
                    match = re.match(r'^"?([a-zA-Z0-9_\-]+)"?\s*[=><!~]+\s*"?([^",\]]*)"?', stripped)
                    if match:
                        name = match.group(1).lower()
                        version = match.group(2).strip()
                        deps[name] = version

        return deps

    def _find_entry_point(self) -> str:
        """Find the main entry point for the project."""
        # Check pyproject.toml scripts
        content = self._read_file("pyproject.toml")
        if content:
            match = re.search(r'\[project\.scripts\]\s*\n\s*(\S+)\s*=\s*"(\S+)"', content)
            if match:
                return match.group(2)

        # Check common entry points
        for candidate in ["main.py", "app.py", "run.py", "manage.py", "cli.py"]:
            if self._file_exists(candidate):
                return candidate

        return "main.py"

    def _detect_project_type(self, blueprint: ProjectBlueprint) -> ProjectType:
        """Classify the project type."""
        categories = {f.category for f in blueprint.frameworks}

        if "frontend" in categories and "backend" in categories:
            return ProjectType.FULLSTACK
        if "frontend" in categories:
            return ProjectType.FRONTEND
        if "backend" in categories:
            return ProjectType.BACKEND
        if "cli" in categories:
            return ProjectType.BACKEND  # CLI tools are deployable backend services
        if "data" in categories or "ml" in categories:
            return ProjectType.BACKEND
        if "worker" in categories:
            return ProjectType.BACKEND

        if len(blueprint.services) > 1:
            return ProjectType.MONOREPO

        # If we detected a runtime and any frameworks, it's a backend
        if blueprint.frameworks:
            return ProjectType.BACKEND

        return ProjectType.UNKNOWN

    def _extract_project_name(self) -> str:
        content = self._read_file("pyproject.toml")
        if content:
            match = re.search(r'^name\s*=\s*"([^"]+)"', content, re.MULTILINE)
            if match:
                return match.group(1)
        return self.root.name

    def _detect_python_version(self) -> str:
        content = self._read_file("pyproject.toml")
        if content:
            match = re.search(r'python_requires\s*=\s*"([^"]+)"', content)
            if match:
                return match.group(1).replace(">=", "").replace("~=", "")
        content = self._read_file(".python-version")
        if content:
            return content.strip()
        return "3.12"

    def _detect_package_manager(self) -> str:
        if self._file_exists("Pipfile"):
            return "pipenv"
        if self._file_exists("poetry.lock"):
            return "poetry"
        if self._file_exists("uv.lock"):
            return "uv"
        return "pip"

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
