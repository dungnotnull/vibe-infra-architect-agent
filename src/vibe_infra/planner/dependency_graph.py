"""Dependency graph builder."""

from __future__ import annotations

from vibe_infra.models.service import ServiceMap
from vibe_infra.models.architecture import DependencyGraph, DependencyEdge


def build_dependency_graph(service_map: ServiceMap) -> DependencyGraph:
    """Build a directed dependency graph from the service map."""
    graph = DependencyGraph()

    # Add all services as nodes
    for name in service_map.services:
        graph.add_node(name)

    # Add edges from service dependencies
    for name, svc in service_map.services.items():
        for dep in svc.depends_on:
            if dep.target_service in service_map.services:
                edge = DependencyEdge(
                    source=name,
                    target=dep.target_service,
                    edge_type=dep.dependency_type,
                    critical=dep.required,
                )
                graph.add_edge(edge)

    # Add external dependencies as nodes (optional)
    for ext_dep in service_map.external_connections:
        if ext_dep.target_service not in graph.nodes:
            graph.add_node(ext_dep.target_service)
            edge = DependencyEdge(
                source="__external__",
                target=ext_dep.target_service,
                edge_type="external",
                critical=False,
            )
            graph.add_edge(edge)

    return graph
