"""Scanner composer — orchestrates multiple scanners and merges results."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from vibe_infra.models.project import ProjectBlueprint, ProjectType
from vibe_infra.scanner.base import BaseScanner
from vibe_infra.scanner.javascript import JavaScriptScanner
from vibe_infra.scanner.python import PythonScanner
from vibe_infra.scanner.java import JavaScanner
from vibe_infra.scanner.go import GoScanner
from vibe_infra.scanner.rust import RustScanner
from vibe_infra.scanner.monorepo import MonorepoScanner

logger = logging.getLogger(__name__)

SCANNER_REGISTRY: list[type[BaseScanner]] = [
    MonorepoScanner,   # Check monorepo first (it delegates internally)
    JavaScriptScanner,
    PythonScanner,
    JavaScanner,
    GoScanner,
    RustScanner,
]


class ScannerComposer:
    """Orchestrates all applicable scanners and merges their blueprints."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def scan(self) -> ProjectBlueprint:
        """Run all applicable scanners and merge results."""
        applicable = []
        for scanner_cls in SCANNER_REGISTRY:
            scanner = scanner_cls(self.root)
            if scanner.can_scan():
                logger.info("Scanner applicable: %s", scanner.LANGUAGE)
                applicable.append(scanner)

        if not applicable:
            logger.warning("No applicable scanner found for %s", self.root)
            return ProjectBlueprint(
                project_name=self.root.name,
                scan_path=str(self.root),
                project_type=ProjectType.UNKNOWN,
            )

        blueprints = [scanner.scan() for scanner in applicable]

        if len(blueprints) == 1:
            return blueprints[0]

        return self._merge_blueprints(blueprints)

    def _merge_blueprints(self, blueprints: list[ProjectBlueprint]) -> ProjectBlueprint:
        """Merge multiple blueprints (monorepo scenario)."""
        primary = blueprints[0].model_copy(deep=True)
        primary.project_type = ProjectType.MONOREPO

        for bp in blueprints[1:]:
            primary.frameworks.extend(bp.frameworks)

            existing_engines = {db.engine for db in primary.databases}
            for db in bp.databases:
                if db.engine not in existing_engines:
                    primary.databases.append(db)
                    existing_engines.add(db.engine)

            primary.dependencies.extend(bp.dependencies)

            existing_vars = {v.name for v in primary.env_vars}
            for v in bp.env_vars:
                if v.name not in existing_vars:
                    primary.env_vars.append(v)
                    existing_vars.add(v.name)

            primary.services[bp.project_name or f"service-{len(primary.services)}"] = bp

        primary.confidence = max(bp.confidence for bp in blueprints)
        return primary
