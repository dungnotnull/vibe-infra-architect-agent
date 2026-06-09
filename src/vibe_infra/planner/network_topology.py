"""Network topology builder."""

from __future__ import annotations

from vibe_infra.models.service import ServiceMap, ServiceType
from vibe_infra.models.architecture import NetworkTopology, NetworkLink, NetworkZone


def build_network_topology(service_map: ServiceMap) -> NetworkTopology:
    """Build a network topology from the service map."""
    topology = NetworkTopology()

    # Classify services into zones
    for name, svc in service_map.services.items():
        if svc.service_type in (ServiceType.WEB_APP, ServiceType.STATIC_SITE, ServiceType.REVERSE_PROXY):
            topology.zones[name] = NetworkZone.PUBLIC
        elif svc.service_type in (ServiceType.API,):
            topology.zones[name] = NetworkZone.PRIVATE
        elif svc.service_type in (ServiceType.DATABASE, ServiceType.CACHE, ServiceType.WORKER):
            topology.zones[name] = NetworkZone.ISOLATED
        else:
            topology.zones[name] = NetworkZone.PRIVATE

    # Build links from dependencies
    for name, svc in service_map.services.items():
        for dep in svc.depends_on:
            target_zone = topology.zones.get(dep.target_service, NetworkZone.PRIVATE)
            link = NetworkLink(
                source=name,
                target=dep.target_service,
                port=dep.port,
                protocol=dep.protocol,
                zone=target_zone,
            )
            topology.add_link(link)

    # If there's a web service, add DNS and SSL
    for name, svc in service_map.services.items():
        if svc.service_type == ServiceType.WEB_APP:
            topology.dns_entries[name] = f"{name}.example.com"
            topology.ssl_required.append(name)

    # Add reverse proxy links (public → private)
    public_services = [n for n, z in topology.zones.items() if z == NetworkZone.PUBLIC]
    private_services = [n for n, z in topology.zones.items() if z == NetworkZone.PRIVATE]

    for pub in public_services:
        for priv in private_services:
            priv_svc = service_map.get_service(priv)
            if priv_svc:
                link = NetworkLink(
                    source=pub,
                    target=priv,
                    port=priv_svc.port,
                    protocol="http",
                    zone=NetworkZone.PRIVATE,
                )
                topology.add_link(link)

    return topology
