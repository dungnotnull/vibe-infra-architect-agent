"""Docker Compose generator — creates docker-compose.yml with health checks, restart policies, and proper networking."""

from __future__ import annotations

from vibe_infra.models.architecture import ArchitecturePlan, DeploymentStrategy
from vibe_infra.models.infrastructure import DockerComposeSpec, InfrastructureOutput
from vibe_infra.models.service import Service, ServiceType
from vibe_infra.generator.base import BaseGenerator


DB_IMAGES = {
    "postgresql": "postgres:16-alpine",
    "mysql": "mysql:8.0",
    "mongodb": "mongo:7",
    "redis": "redis:7-alpine",
    "elasticsearch": "elasticsearch:8.12.0",
    "mariadb": "mariadb:11",
    "sqlite": None,
}

DB_HEALTH_QUERIES = {
    "postgresql": {"test": "pg_isready -U app", "interval": "10s", "timeout": "5s", "retries": 5},
    "mysql": {"test": "mysqladmin ping -h localhost -u root -p${DB_PASSWORD}", "interval": "10s", "timeout": "5s", "retries": 5},
    "mongodb": {"test": "mongosh --eval 'db.adminCommand(\"ping\")'", "interval": "10s", "timeout": "5s", "retries": 5},
    "redis": {"test": "redis-cli ping", "interval": "10s", "timeout": "5s", "retries": 5},
    "elasticsearch": {"test": "curl -f http://localhost:9200/_cluster/health", "interval": "15s", "timeout": "10s", "retries": 10},
    "mariadb": {"test": "mysqladmin ping -h localhost -u root -p${DB_PASSWORD}", "interval": "10s", "timeout": "5s", "retries": 5},
}


class DockerComposeGenerator(BaseGenerator):
    """Generates production-grade docker-compose.yml with health checks, restart policies, and networking."""

    def generate(self) -> InfrastructureOutput:
        output = InfrastructureOutput()
        compose = self._build_compose()
        output.docker_compose = compose
        output.add_file("docker-compose.yml", compose.content)
        return output

    def _build_compose(self) -> DockerComposeSpec:
        services_yaml_parts: list[str] = []
        networks: set[str] = set()
        volumes: set[str] = set()
        service_names: list[str] = []

        for name, svc in self.plan.service_map.services.items():
            if svc.service_type == ServiceType.DATABASE:
                continue
            service_names.append(name)
            networks.add("app-network")
            services_yaml_parts.append(self._build_app_service(name, svc))

        for name, svc in self.plan.service_map.services.items():
            if svc.service_type != ServiceType.DATABASE:
                continue
            service_names.append(name)
            networks.add("app-network")
            db_name = name.replace("-", "_")
            volume_name = f"{db_name}-data"
            volumes.add(volume_name)
            services_yaml_parts.append(self._build_db_service(name, svc, volume_name))

        has_public = any(
            s.service_type in (ServiceType.WEB_APP, ServiceType.API)
            for s in self.plan.service_map.services.values()
        )
        if has_public:
            service_names.append("nginx")
            networks.add("app-network")
            services_yaml_parts.append(self._build_nginx_service())

        compose_content = self._assemble_compose(
            services_yaml_parts, list(networks), list(volumes)
        )

        return DockerComposeSpec(
            content=compose_content,
            services=service_names,
            networks=list(networks),
            volumes=list(volumes),
        )

    def _build_app_service(self, name: str, svc: Service) -> str:
        port = svc.port or 3000
        build_context = svc.build_context or "."
        dockerfile = svc.dockerfile_path or f"Dockerfile.{name}"
        health_path = svc.health_check_path or "/health"

        env_lines = []
        for env_key, env_val in svc.env_vars.items():
            env_lines.append(f"      - {env_key}={env_val}")
        for secret in svc.secrets:
            env_lines.append(f"      - {secret}=${{{secret}}}")

        depends_lines = []
        for dep in svc.depends_on:
            condition = "service_healthy" if dep.target_service in {
                n for n, s in self.plan.service_map.services.items()
                if s.service_type == ServiceType.DATABASE
            } else "service_started"
            depends_lines.append(f"        {dep.target_service}:\n          condition: {condition}")

        env_section = "\n".join(env_lines) if env_lines else "      # See .env file"
        depends_section = "\n".join(depends_lines)

        lines = [
            f"    {name}:",
            f"      build:",
            f"        context: {build_context}",
            f"        dockerfile: {dockerfile}",
        ]

        if svc.build_args:
            lines.append("        args:")
            for k, v in svc.build_args.items():
                lines.append(f"          {k}: {v}")

        lines.extend([
            f"      container_name: {name}",
            f"      ports:",
            f"        - \"{port}:{port}\"",
            f"      environment:",
            env_section,
            f"      healthcheck:",
            f"        test: [\"CMD\", \"curl\", \"-f\", \"http://localhost:{port}{health_path}\"]",
            f"        interval: 30s",
            f"        timeout: 10s",
            f"        retries: 3",
            f"        start_period: 40s",
            f"      restart: unless-stopped",
            f"      networks:",
            f"        - app-network",
        ])

        if depends_section:
            lines.append(f"      depends_on:")
            lines.append(depends_section)

        return "\n".join(lines)

    def _build_db_service(self, name: str, svc: Service, volume_name: str) -> str:
        image = DB_IMAGES.get(name)
        if not image:
            return ""

        port = svc.port or 5432
        health = DB_HEALTH_QUERIES.get(name, {"test": "true", "interval": "10s", "timeout": "5s", "retries": 5})

        env_lines: list[str] = []
        if "postgres" in name.lower():
            env_lines = [
                "      - POSTGRES_USER=app",
                "      - POSTGRES_PASSWORD=${DB_PASSWORD}",
                "      - POSTGRES_DB=app",
            ]
        elif "mysql" in name.lower() or "mariadb" in name.lower():
            env_lines = [
                "      - MYSQL_ROOT_PASSWORD=${DB_PASSWORD}",
                "      - MYSQL_DATABASE=app",
                "      - MYSQL_USER=app",
                "      - MYSQL_PASSWORD=${DB_PASSWORD}",
            ]
        elif "mongo" in name.lower():
            env_lines = [
                "      - MONGO_INITDB_ROOT_USERNAME=app",
                "      - MONGO_INITDB_ROOT_PASSWORD=${DB_PASSWORD}",
            ]
        elif "redis" in name.lower():
            env_lines = [
                "      - REDIS_PASSWORD=${REDIS_PASSWORD}",
            ]

        env_section = "\n".join(env_lines) if env_lines else "      # No config"

        health_test = health["test"]
        health_interval = health["interval"]
        health_timeout = health["timeout"]
        health_retries = health["retries"]

        data_path = self._db_data_path(name)

        lines = [
            f"    {name}:",
            f"      image: {image}",
            f"      container_name: {name}",
            f"      ports:",
            f"        - \"{port}:{port}\"",
            f"      environment:",
            env_section,
            f"      healthcheck:",
            f"        test: {health_test}" if not health_test.startswith("[") else f"        test: {health_test}",
            f"        interval: {health_interval}",
            f"        timeout: {health_timeout}",
            f"        retries: {health_retries}",
            f"      volumes:",
            f"        - {volume_name}:{data_path}",
            f"      restart: unless-stopped",
            f"      networks:",
            f"        - app-network",
        ]

        return "\n".join(lines)

    def _build_nginx_service(self) -> str:
        return """    nginx:
      image: nginx:alpine
      container_name: nginx
      ports:
        - "80:80"
        - "443:443"
      volumes:
        - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
        - ./nginx/conf.d:/etc/nginx/conf.d:ro
        - ./nginx/ssl:/etc/nginx/ssl:ro
        - ./certbot/conf:/etc/letsencrypt:ro
        - ./certbot/www:/var/www/certbot:ro
      depends_on:""" + self._nginx_depends_on() + """
      healthcheck:
        test: ["CMD", "curl", "-f", "http://localhost:80/nginx-health"]
        interval: 30s
        timeout: 10s
        retries: 3
      restart: unless-stopped
      networks:
        - app-network
"""

    def _nginx_depends_on(self) -> str:
        lines = []
        for name, svc in self.plan.service_map.services.items():
            if svc.service_type in (ServiceType.WEB_APP, ServiceType.API):
                lines.append(f"        {name}:\n          condition: service_healthy")
        return "\n" + "\n".join(lines)

    def _assemble_compose(self, services: list[str], networks: list[str], volumes: list[str]) -> str:
        networks_yaml = "\n".join(f"  {n}:" for n in networks) if networks else "  app-network:"
        volumes_yaml = "\n".join(f"  {v}:" for v in volumes) if volumes else ""

        services_section = "\n\n".join(services)

        result = f"""version: "3.9"

services:
{services_section}
"""
        if networks_yaml:
            result += f"""
networks:
{networks_yaml}
"""
        if volumes_yaml:
            result += f"""
volumes:
{volumes_yaml}
"""
        return result

    def _db_data_path(self, engine: str) -> str:
        paths = {
            "postgresql": "/var/lib/postgresql/data",
            "mysql": "/var/lib/mysql",
            "mariadb": "/var/lib/mysql",
            "mongodb": "/data/db",
            "redis": "/data",
            "elasticsearch": "/usr/share/elasticsearch/data",
        }
        return paths.get(engine, "/data")
