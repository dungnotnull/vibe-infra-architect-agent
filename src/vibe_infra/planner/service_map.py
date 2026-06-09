"""Service map builder — creates the service topology from a blueprint."""

from __future__ import annotations

from vibe_infra.models.project import ProjectBlueprint, ProjectType, FrameworkInfo
from vibe_infra.models.service import Service, ServiceType, ServiceMap, ServiceDependency


# Framework → default service type mapping
FRAMEWORK_SERVICE_TYPE: dict[str, ServiceType] = {
    "next": ServiceType.WEB_APP,
    "react": ServiceType.STATIC_SITE,
    "vue": ServiceType.STATIC_SITE,
    "nuxt": ServiceType.WEB_APP,
    "svelte": ServiceType.STATIC_SITE,
    "gatsby": ServiceType.STATIC_SITE,
    "express": ServiceType.API,
    "nest": ServiceType.API,
    "nestjs": ServiceType.API,
    "fastify": ServiceType.API,
    "django": ServiceType.API,
    "flask": ServiceType.API,
    "fastapi": ServiceType.API,
    "spring-boot": ServiceType.API,
    "celery": ServiceType.WORKER,
    "bull": ServiceType.WORKER,
    "bullmq": ServiceType.WORKER,
}

# Framework → default port
FRAMEWORK_DEFAULT_PORT: dict[str, int] = {
    "next": 3000,
    "react": 3000,
    "nuxt": 3000,
    "vue": 8080,
    "express": 3000,
    "nest": 3000,
    "nestjs": 3000,
    "fastify": 3000,
    "django": 8000,
    "flask": 5000,
    "fastapi": 8000,
    "spring-boot": 8080,
}


def build_service_map(blueprint: ProjectBlueprint) -> ServiceMap:
    """Build a service map from the project blueprint."""
    service_map = ServiceMap()

    if blueprint.project_type == ProjectType.MONOREPO and blueprint.services:
        # Monorepo: each sub-service becomes its own service
        for svc_name, sub_bp in blueprint.services.items():
            for fw in sub_bp.frameworks:
                svc = _framework_to_service(svc_name, fw, sub_bp)
                service_map.add_service(svc)
            if not sub_bp.frameworks:
                svc = Service(
                    name=svc_name,
                    service_type=ServiceType.WEB_APP,
                    language=sub_bp.runtime.language if sub_bp.runtime else None,
                )
                service_map.add_service(svc)
    else:
        # Single project: create services from frameworks
        for fw in blueprint.frameworks:
            svc_name = fw.name
            svc = _framework_to_service(svc_name, fw, blueprint)
            service_map.add_service(svc)

    # Add database services
    for db in blueprint.databases:
        db_port = _db_default_port(db.engine)
        db_svc = Service(
            name=db.engine,
            service_type=ServiceType.DATABASE,
            port=db_port,
            internal_port=db_port,
        )
        service_map.add_service(db_svc)

    # Wire dependencies: all app services depend on database services
    db_names = [db.engine for db in blueprint.databases]
    app_services = [
        s for s in service_map.services.values()
        if s.service_type in (ServiceType.WEB_APP, ServiceType.API)
    ]
    for app_svc in app_services:
        for db_name in db_names:
            db_svc = service_map.get_service(db_name)
            if db_svc:
                app_svc.depends_on.append(ServiceDependency(
                    target_service=db_name,
                    dependency_type="data",
                    port=db_svc.port,
                    protocol="tcp",
                ))

    return service_map


def _framework_to_service(name: str, fw: FrameworkInfo, blueprint: ProjectBlueprint) -> Service:
    """Convert a framework detection result into a Service."""
    svc_type = FRAMEWORK_SERVICE_TYPE.get(fw.name, ServiceType.WEB_APP)
    port = FRAMEWORK_DEFAULT_PORT.get(fw.name, 3000)
    language = blueprint.runtime.language if blueprint.runtime else None

    return Service(
        name=name,
        service_type=svc_type,
        framework=fw.name,
        language=language,
        runtime_version=blueprint.runtime.runtime_version if blueprint.runtime else None,
        port=port,
        internal_port=port,
        health_check_path="/health" if svc_type in (ServiceType.API, ServiceType.WEB_APP) else None,
        dockerfile_path=f"services/{name}/Dockerfile" if blueprint.project_type == ProjectType.MONOREPO else "Dockerfile",
        build_context=f"services/{name}" if blueprint.project_type == ProjectType.MONOREPO else ".",
    )


def _db_default_port(engine: str) -> int:
    """Return the default port for a database engine."""
    ports = {
        "postgresql": 5432,
        "mysql": 3306,
        "mongodb": 27017,
        "redis": 6379,
        "sqlite": 0,
        "elasticsearch": 9200,
    }
    return ports.get(engine, 5432)
