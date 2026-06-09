"""JavaScript / TypeScript scanner — detects Node.js ecosystems including CLI and tool frameworks."""

from __future__ import annotations

import json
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


# Framework detection hints: dependency-name -> metadata
JS_FRAMEWORK_HINTS: dict[str, dict[str, str]] = {
    # Web frameworks
    "next": {"name": "next", "category": "frontend", "entry_point": "next start", "build_tool": "npm"},
    "react": {"name": "react", "category": "frontend", "build_tool": "npm"},
    "vue": {"name": "vue", "category": "frontend", "build_tool": "npm"},
    "nuxt": {"name": "nuxt", "category": "frontend", "entry_point": "nuxt start", "build_tool": "npm"},
    "express": {"name": "express", "category": "backend", "build_tool": "npm"},
    "nest": {"name": "nestjs", "category": "backend", "entry_point": "node dist/main.js", "build_tool": "npm"},
    "fastify": {"name": "fastify", "category": "backend", "build_tool": "npm"},
    "koa": {"name": "koa", "category": "backend", "build_tool": "npm"},
    "svelte": {"name": "svelte", "category": "frontend", "build_tool": "npm"},
    "gatsby": {"name": "gatsby", "category": "frontend", "build_tool": "npm"},
    "remix": {"name": "remix", "category": "frontend", "build_tool": "npm"},
    "vite": {"name": "vite", "category": "frontend", "build_tool": "npm"},
    # CLI / tool frameworks
    "commander": {"name": "commander", "category": "cli", "build_tool": "npm"},
    "yargs": {"name": "yargs", "category": "cli", "build_tool": "npm"},
    "inquirer": {"name": "inquirer", "category": "cli", "build_tool": "npm"},
    "chalk": {"name": "chalk", "category": "cli", "build_tool": "npm"},
    "ora": {"name": "ora", "category": "cli", "build_tool": "npm"},
}

# Database-related dependencies
DB_HINTS: dict[str, str] = {
    "pg": "postgresql",
    "mysql2": "mysql",
    "mongodb": "mongodb",
    "mongoose": "mongodb",
    "redis": "redis",
    "ioredis": "redis",
    "prisma": "postgresql",
    "typeorm": "postgresql",
    "sequelize": "postgresql",
    "knex": "postgresql",
    "better-sqlite3": "sqlite",
}

# Common service dependencies
SERVICE_HINTS: dict[str, tuple[str, str]] = {
    "stripe": ("payment", "Stripe payments"),
    "sendgrid": ("email", "SendGrid email"),
    "nodemailer": ("email", "Nodemailer"),
    "aws-sdk": ("storage", "AWS SDK"),
    "@aws-sdk": ("storage", "AWS SDK v3"),
    "cloudinary": ("storage", "Cloudinary media"),
    "bull": ("queue", "Bull queue"),
    "bullmq": ("queue", "BullMQ queue"),
    "socket.io": ("realtime", "Socket.IO"),
    "jsonwebtoken": ("auth", "JWT"),
    "passport": ("auth", "Passport.js"),
    "cors": ("infra", "CORS"),
}


class JavaScriptScanner(BaseScanner):
    LANGUAGE = "javascript"
    FILE_PATTERNS = ["package.json"]
    FRAMEWORK_HINTS = JS_FRAMEWORK_HINTS

    def can_scan(self) -> bool:
        return self._file_exists("package.json")

    def scan(self) -> ProjectBlueprint:
        blueprint = ProjectBlueprint(
            project_name=self._extract_project_name(),
            scan_path=str(self.root),
        )

        pkg = self._load_package_json()
        if not pkg:
            return blueprint

        # Runtime
        engines = pkg.get("engines", {})
        node_version = engines.get("node", "20")
        pkg_manager = self._detect_package_manager()
        is_ts = self._file_exists("tsconfig.json")

        blueprint.runtime = RuntimeInfo(
            language="typescript" if is_ts else "javascript",
            runtime_version=node_version,
            package_manager=pkg_manager,
            runtime="node",
        )

        # Frameworks
        all_deps: dict[str, str] = {}
        all_deps.update(pkg.get("dependencies", {}))
        all_deps.update(pkg.get("devDependencies", {}))

        for match in self._detect_frameworks_from_deps(all_deps, JS_FRAMEWORK_HINTS):
            blueprint.frameworks.append(FrameworkInfo(**match))

        # If no framework detected but we have a package.json, it's still a Node project
        if not blueprint.frameworks:
            entry = pkg.get("main", "index.js")
            scripts = pkg.get("scripts", {})
            if "start" in scripts:
                entry = scripts["start"]
            blueprint.frameworks.append(FrameworkInfo(
                name="node",
                category="cli",
                build_tool=pkg_manager,
                entry_point=entry,
            ))

        # Databases
        for dep_name, version in all_deps.items():
            lower = dep_name.lower()
            for db_hint, engine in DB_HINTS.items():
                if db_hint in lower:
                    blueprint.databases.append(DatabaseInfo(engine=engine))

        # Service dependencies
        for dep_name, version in all_deps.items():
            lower = dep_name.lower()
            for hint, (category, desc) in SERVICE_HINTS.items():
                if hint in lower:
                    blueprint.dependencies.append(DependencyInfo(
                        name=dep_name, category=category, required=True,
                    ))

        # Environment variables
        self._detect_env_vars(blueprint)

        # Project type
        blueprint.project_type = self._detect_project_type(blueprint)

        # Existing infra
        blueprint.dockerfile_exists = self._file_exists("Dockerfile")
        blueprint.compose_exists = self._file_exists("docker-compose.yml", "docker-compose.yaml")
        blueprint.cicd_exists = self._file_exists(".github/workflows", ".gitlab-ci.yml")

        # Detected files
        for pattern in ["package.json", "tsconfig.json", "Dockerfile", ".env.example", "next.config.js", "next.config.ts"]:
            if self._file_exists(pattern):
                blueprint.detected_files[pattern] = "js/ts config"

        blueprint.confidence = 0.9 if blueprint.frameworks else 0.5
        return blueprint

    def _detect_project_type(self, blueprint: ProjectBlueprint) -> ProjectType:
        categories = {f.category for f in blueprint.frameworks}
        if "frontend" in categories and "backend" in categories:
            return ProjectType.FULLSTACK
        if "frontend" in categories:
            return ProjectType.FRONTEND
        if "backend" in categories:
            return ProjectType.BACKEND
        if "cli" in categories:
            return ProjectType.BACKEND
        if len(blueprint.services) > 1:
            return ProjectType.MONOREPO
        if blueprint.frameworks:
            return ProjectType.BACKEND
        return ProjectType.UNKNOWN

    def _load_package_json(self) -> dict[str, Any] | None:
        content = self._read_file("package.json")
        if not content:
            return None
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return None

    def _extract_project_name(self) -> str:
        pkg = self._load_package_json()
        if pkg:
            return pkg.get("name", self.root.name)
        return self.root.name

    def _detect_package_manager(self) -> str:
        if self._file_exists("pnpm-lock.yaml"):
            return "pnpm"
        if self._file_exists("yarn.lock"):
            return "yarn"
        if self._file_exists("bun.lockb"):
            return "bun"
        return "npm"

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
