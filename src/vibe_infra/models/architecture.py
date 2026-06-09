"""Architecture plan models — the output of Layer 2 (Architecture Planner)."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from vibe_infra.models.service import ServiceMap


class DeploymentStrategy(str, Enum):
    SINGLE_VM = "single_vm"
    DOCKER_COMPOSE = "docker_compose"
    KUBERNETES = "kubernetes"
    SERVERLESS = "serverless"
    HYBRID = "hybrid"


class NetworkZone(str, Enum):
    PUBLIC = "public"
    PRIVATE = "private"
    ISOLATED = "isolated"


class NetworkLink(BaseModel):
    """A network connection between two zones or services."""

    source: str
    target: str
    port: int | None = None
    protocol: str = "http"
    zone: NetworkZone = NetworkZone.PRIVATE


class NetworkTopology(BaseModel):
    """Network layout for the infrastructure."""

    zones: dict[str, NetworkZone] = Field(default_factory=dict)
    links: list[NetworkLink] = Field(default_factory=list)
    dns_entries: dict[str, str] = Field(default_factory=dict)
    ssl_required: list[str] = Field(default_factory=list)

    def add_link(self, link: NetworkLink) -> None:
        self.links.append(link)


class DependencyEdge(BaseModel):
    """A directed edge in the dependency graph."""

    source: str
    target: str
    edge_type: str = "depends_on"
    critical: bool = False


class DependencyGraph(BaseModel):
    """Directed acyclic graph of service dependencies."""

    nodes: list[str] = Field(default_factory=list)
    edges: list[DependencyEdge] = Field(default_factory=list)

    def add_node(self, name: str) -> None:
        if name not in self.nodes:
            self.nodes.append(name)

    def add_edge(self, edge: DependencyEdge) -> None:
        self.edges.append(edge)

    def topological_order(self) -> list[str]:
        """Return services in dependency-safe order."""
        in_degree: dict[str, int] = {n: 0 for n in self.nodes}
        for edge in self.edges:
            in_degree[edge.target] = in_degree.get(edge.target, 0) + 1

        queue = [n for n in self.nodes if in_degree.get(n, 0) == 0]
        order: list[str] = []

        while queue:
            node = queue.pop(0)
            order.append(node)
            for edge in self.edges:
                if edge.source == node:
                    in_degree[edge.target] -= 1
                    if in_degree[edge.target] == 0:
                        queue.append(edge.target)

        return order


class ArchitecturePlan(BaseModel):
    """Complete architecture plan — the output of Layer 2."""

    strategy: DeploymentStrategy = DeploymentStrategy.DOCKER_COMPOSE
    service_map: ServiceMap = Field(default_factory=ServiceMap)
    network: NetworkTopology = Field(default_factory=NetworkTopology)
    dependency_graph: DependencyGraph = Field(default_factory=DependencyGraph)
    reasoning: str = ""
    confidence: float = 0.0

    class Config:
        extra = "allow"
