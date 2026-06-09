"""Java / Spring Boot scanner."""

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
    DatabaseInfo,
)
from vibe_infra.scanner.base import BaseScanner


JAVA_FRAMEWORK_HINTS: dict[str, dict[str, str]] = {
    "spring-boot": {"name": "spring-boot", "category": "backend", "build_tool": "maven", "entry_point": "SpringApplication.run"},
    "spring-boot-starter": {"name": "spring-boot", "category": "backend", "build_tool": "maven"},
    "quarkus": {"name": "quarkus", "category": "backend", "build_tool": "maven"},
    "micronaut": {"name": "micronaut", "category": "backend", "build_tool": "maven"},
}


class JavaScanner(BaseScanner):
    LANGUAGE = "java"
    FILE_PATTERNS = ["pom.xml", "build.gradle", "build.gradle.kts"]

    def can_scan(self) -> bool:
        return self._file_exists("pom.xml", "build.gradle", "build.gradle.kts")

    def scan(self) -> ProjectBlueprint:
        blueprint = ProjectBlueprint(
            project_name=self._extract_project_name(),
            scan_path=str(self.root),
        )

        deps = self._parse_dependencies()
        build_tool = self._detect_build_tool()

        blueprint.runtime = RuntimeInfo(
            language="java",
            runtime_version=self._detect_java_version(),
            package_manager=build_tool,
            runtime="jvm",
        )

        for match in self._detect_frameworks_from_deps(deps, JAVA_FRAMEWORK_HINTS):
            framework_info = FrameworkInfo(**match)
            framework_info.build_tool = build_tool
            blueprint.frameworks.append(framework_info)

        # Database
        for dep_name in deps:
            lower = dep_name.lower()
            if "postgresql" in lower or "psql" in lower:
                blueprint.databases.append(DatabaseInfo(engine="postgresql"))
            elif "mysql" in lower:
                blueprint.databases.append(DatabaseInfo(engine="mysql"))
            elif "mongodb" in lower:
                blueprint.databases.append(DatabaseInfo(engine="mongodb"))
            elif "redis" in lower:
                blueprint.databases.append(DatabaseInfo(engine="redis", role="cache"))

        blueprint.project_type = self._detect_project_type(blueprint)
        blueprint.dockerfile_exists = self._file_exists("Dockerfile")
        blueprint.compose_exists = self._file_exists("docker-compose.yml", "docker-compose.yaml")

        blueprint.confidence = 0.85 if blueprint.frameworks else 0.5
        return blueprint

    def _parse_dependencies(self) -> dict[str, str]:
        deps: dict[str, str] = {}
        content = self._read_file("pom.xml")
        if content:
            for match in re.finditer(r"<dependency>\s*<groupId>([^<]+)</groupId>\s*<artifactId>([^<]+)</artifactId>(?:\s*<version>([^<]*))?", content):
                group = match.group(1).strip()
                artifact = match.group(2).strip()
                version = match.group(3) or ""
                deps[artifact.lower()] = version
        return deps

    def _extract_project_name(self) -> str:
        content = self._read_file("pom.xml")
        if content:
            match = re.search(r"<artifactId>([^<]+)</artifactId>", content)
            if match:
                return match.group(1)
        return self.root.name

    def _detect_java_version(self) -> str:
        content = self._read_file("pom.xml")
        if content:
            match = re.search(r"<java.version>([^<]+)</java.version>", content)
            if match:
                return match.group(1)
        return "21"

    def _detect_build_tool(self) -> str:
        if self._file_exists("pom.xml"):
            return "maven"
        if self._file_exists("build.gradle.kts"):
            return "gradle-kotlin"
        if self._file_exists("build.gradle"):
            return "gradle"
        return "maven"
