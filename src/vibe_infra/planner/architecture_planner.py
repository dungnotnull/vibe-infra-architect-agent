"""Architecture planner — composes service map, network topology, and dependency graph."""

from __future__ import annotations

import logging

from vibe_infra.models.project import ProjectBlueprint, ProjectType
from vibe_infra.models.architecture import ArchitecturePlan, DeploymentStrategy
from vibe_infra.models.service import Service, ServiceType, ServiceDependency
from vibe_infra.planner.base import BasePlanner
from vibe_infra.planner.service_map import build_service_map, _db_default_port
from vibe_infra.models.service import Service, ServiceDependency
from vibe_infra.planner.network_topology import build_network_topology
from vibe_infra.planner.dependency_graph import build_dependency_graph

logger = logging.getLogger(__name__)


class ArchitecturePlanner(BasePlanner):
    """Main planner that decides deployment strategy and builds the full architecture."""

    def plan(self) -> ArchitecturePlan:
        """Generate the full architecture plan."""
        service_map = build_service_map(self.blueprint)

        # Ensure at least one service exists — create a default if none
        if not service_map.services:
            service_map = self._create_default_service(service_map)

        network = build_network_topology(service_map)
        dep_graph = build_dependency_graph(service_map)
        strategy = self._decide_strategy(service_map)

        plan = ArchitecturePlan(
            strategy=strategy,
            service_map=service_map,
            network=network,
            dependency_graph=dep_graph,
            reasoning=self._generate_reasoning(strategy, service_map),
            confidence=0.85,
        )

        logger.info(
            "Architecture plan: strategy=%s, services=%d",
            strategy.value,
            len(service_map.services),
        )
        return plan

    def _create_default_service(self, service_map) -> "ServiceMap":
        """Create a default app service when no frameworks produce one."""
        from vibe_infra.models.service import Service, ServiceMap

        runtime = self.blueprint.runtime
        language = runtime.language if runtime else "python"
        version = runtime.runtime_version if runtime else "3.12"
        entry = "main.py"
        port = 8000

        if language in ("javascript", "typescript"):
            entry = "index.js"
            port = 3000
        elif language == "java":
            entry = "app.jar"
            port = 8080
        elif language == "go":
            entry = "main.go"
            port = 8080
        elif language == "rust":
            entry = "src/main.rs"
            port = 8080

        # Try to find actual entry point from detected files or package data
        if self.blueprint.frameworks:
            fw = self.blueprint.frameworks[0]
            if fw.entry_point:
                entry = fw.entry_point

        service = Service(
            name="app",
            service_type=ServiceType.API,
            framework=self.blueprint.frameworks[0].name if self.blueprint.frameworks else language,
            language=language,
            runtime_version=version,
            port=port,
            internal_port=port,
            health_check_path="/health",
            dockerfile_path="Dockerfile",
            build_context=".",
        )

        service_map.add_service(service)

        # Add databases if detected
        for db in self.blueprint.databases:
            from vibe_infra.planner.service_map import _db_default_port
            db_svc = Service(
                name=db.engine,
                service_type=ServiceType.DATABASE,
                port=_db_default_port(db.engine),
                internal_port=_db_default_port(db.engine),
            )
            service_map.add_service(db_svc)
            service.depends_on.append(
                ServiceDependency(
                    target_service=db.engine,
                    dependency_type="data",
                    port=_db_default_port(db.engine),
                    protocol="tcp",
                )
            )

        return service_map

    def _decide_strategy(self, service_map) -> DeploymentStrategy:
        """Decide deployment strategy based on project complexity."""
        num_services = len(service_map.services)
        has_databases = any(
            s.service_type == ServiceType.DATABASE
            for s in service_map.services.values()
        )
        has_workers = any(
            s.service_type == ServiceType.WORKER
            for s in service_map.services.values()
        )

        if num_services <= 2 and not has_databases:
            return DeploymentStrategy.SINGLE_VM
        if num_services <= 5:
            return DeploymentStrategy.DOCKER_COMPOSE
        if num_services > 5 or has_workers:
            return DeploymentStrategy.KUBERNETES
        return DeploymentStrategy.DOCKER_COMPOSE

    def _generate_reasoning(self, strategy: DeploymentStrategy, service_map) -> str:
        """Generate human-readable reasoning."""
        num = len(service_map.services)
        reasons = {
            DeploymentStrategy.SINGLE_VM: f"Small project ({num} service). A single VM or simple container deployment is sufficient.",
            DeploymentStrategy.DOCKER_COMPOSE: f"Moderate complexity ({num} services). Docker Compose provides good orchestration with simple configuration.",
            DeploymentStrategy.KUBERNETES: f"High complexity ({num} services). Kubernetes provides the scalability and management needed.",
            DeploymentStrategy.SERVERLESS: "Serverless architecture recommended for event-driven workloads.",
            DeploymentStrategy.HYBRID: "Mixed workload types suggest a hybrid deployment strategy.",
        }
        return reasons.get(strategy, f"Strategy: {strategy.value}")


