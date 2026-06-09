"""Monorepo scanner — detects Nx, Turborepo, Lerna, and workspace-based monorepos."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from vibe_infra.models.project import ProjectBlueprint, ProjectType, RuntimeInfo
from vibe_infra.scanner.base import BaseScanner
from vibe_infra.scanner.javascript import JavaScriptScanner
from vibe_infra.scanner.python import PythonScanner


MONOREPO_MARKERS = {
    "nx": ["nx.json"],
    "turborepo": ["turbo.json"],
    "lerna": ["lerna.json"],
    "pnpm_workspace": ["pnpm-workspace.yaml"],
    "yarn_workspace": ["package.json"],  # checked with workloads field
    "npm_workspace": ["package.json"],    # checked with workloads field
}


class MonorepoScanner(BaseScanner):
    LANGUAGE = "monorepo"
    FILE_PATTERNS = ["nx.json", "turbo.json", "lerna.json", "pnpm-workspace.yaml"]

    def can_scan(self) -> bool:
        for marker in ["nx.json", "turbo.json", "lerna.json", "pnpm-workspace.yaml"]:
            if self._file_exists(marker):
                return True
        pkg = self._read_file("package.json")
        if pkg:
            try:
                data = json.loads(pkg)
                if "workspaces" in data:
                    return True
            except json.JSONDecodeError:
                pass
        return False

    def scan(self) -> ProjectBlueprint:
        blueprint = ProjectBlueprint(
            project_name=self._extract_project_name(),
            scan_path=str(self.root),
            project_type=ProjectType.MONOREPO,
        )

        monorepo_type = self._detect_monorepo_type()
        workspaces = self._discover_workspaces()

        blueprint.runtime = RuntimeInfo(
            language="typescript" if self._file_exists("tsconfig.json") else "javascript",
            runtime_version="20",
            package_manager=self._detect_pkg_manager(),
            runtime="node",
        )

        for ws_path in workspaces:
            ws_root = self.root / ws_path
            if not ws_root.exists():
                ws_root = self.root / ws_path.split("/")[0]
                if not ws_root.is_dir():
                    continue

            sub_scanner = self._pick_scanner(ws_root)
            if sub_scanner and sub_scanner.can_scan():
                sub_bp = sub_scanner.scan()
                service_name = ws_path.replace("/", "-").replace("\\", "-")
                blueprint.services[service_name] = sub_bp
                blueprint.frameworks.extend(sub_bp.frameworks)
                blueprint.databases.extend(sub_bp.databases)
                blueprint.dependencies.extend(sub_bp.dependencies)

        # Deduplicate
        seen_engines = set()
        unique_dbs = []
        for db in blueprint.databases:
            if db.engine not in seen_engines:
                unique_dbs.append(db)
                seen_engines.add(db.engine)
        blueprint.databases = unique_dbs

        blueprint.detected_files[f"monorepo-{monorepo_type}"] = "monorepo config"
        blueprint.confidence = 0.9
        return blueprint

    def _detect_monorepo_type(self) -> str:
        if self._file_exists("nx.json"):
            return "nx"
        if self._file_exists("turbo.json"):
            return "turborepo"
        if self._file_exists("lerna.json"):
            return "lerna"
        if self._file_exists("pnpm-workspace.yaml"):
            return "pnpm"
        pkg = self._read_file("package.json")
        if pkg:
            try:
                data = json.loads(pkg)
                if "workspaces" in data:
                    return "npm-yarn"
            except json.JSONDecodeError:
                pass
        return "unknown"

    def _discover_workspaces(self) -> list[str]:
        workspaces: list[str] = []

        # pnpm workspaces
        pnpm_ws = self._read_file("pnpm-workspace.yaml")
        if pnpm_ws:
            for line in pnpm_ws.splitlines():
                line = line.strip()
                if line.startswith("- ") or line.startswith("- "):
                    pattern = line.lstrip("- ").strip().strip("'\"")
                    workspaces.extend(self._glob_dirs(pattern))

        # npm/yarn workspaces
        pkg = self._read_file("package.json")
        if pkg:
            try:
                data = json.loads(pkg)
                ws_list = data.get("workspaces", [])
                if isinstance(ws_list, dict):
                    ws_list = ws_list.get("packages", [])
                for pattern in ws_list:
                    workspaces.extend(self._glob_dirs(pattern))
            except json.JSONDecodeError:
                pass

        # lerna.json
        lerna = self._read_file("lerna.json")
        if lerna:
            try:
                data = json.loads(lerna)
                for pattern in data.get("packages", []):
                    workspaces.extend(self._glob_dirs(pattern))
            except json.JSONDecodeError:
                pass

        return list(set(workspaces))

    def _glob_dirs(self, pattern: str) -> list[str]:
        """Resolve glob patterns like 'apps/*' or 'packages/*' to actual directories."""
        results: list[str] = []
        parts = pattern.split("*")
        if len(parts) == 2:
            base_dir = parts[0].rstrip("/")
            base_path = self.root / base_dir
            if base_path.is_dir():
                for child in base_path.iterdir():
                    if child.is_dir() and not child.name.startswith("."):
                        rel = str(child.relative_to(self.root)).replace("\\", "/")
                        results.append(rel)
        return results

    def _pick_scanner(self, path: Path) -> BaseScanner | None:
        js = JavaScriptScanner(path)
        if js.can_scan():
            return js
        py = PythonScanner(path)
        if py.can_scan():
            return py
        return None

    def _extract_project_name(self) -> str:
        pkg = self._read_file("package.json")
        if pkg:
            try:
                data = json.loads(pkg)
                return data.get("name", self.root.name)
            except json.JSONDecodeError:
                pass
        return self.root.name

    def _detect_pkg_manager(self) -> str:
        if self._file_exists("pnpm-lock.yaml") or self._file_exists("pnpm-workspace.yaml"):
            return "pnpm"
        if self._file_exists("yarn.lock"):
            return "yarn"
        return "npm"
