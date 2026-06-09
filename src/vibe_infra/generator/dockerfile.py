"""Dockerfile generator — creates Dockerfiles for each service."""

from __future__ import annotations

from vibe_infra.models.architecture import ArchitecturePlan
from vibe_infra.models.infrastructure import DockerfileSpec, InfrastructureOutput
from vibe_infra.models.service import ServiceType
from vibe_infra.generator.base import BaseGenerator


# Language → base image templates
BASE_IMAGES = {
    "node": {
        "template": "node:{version}-alpine",
        "default_version": "20",
    },
    "python": {
        "template": "python:{version}-slim",
        "default_version": "3.12",
    },
    "java": {
        "template": "eclipse-temurin:{version}-jdk-alpine",
        "default_version": "21",
    },
    "go": {
        "template": "golang:{version}-alpine",
        "default_version": "1.22",
    },
}

# Service type → Dockerfile templates
DOCKERFILE_TEMPLATES = {
    "node_nextjs": '''FROM node:{node_version}-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:{node_version}-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public
EXPOSE {port}
CMD ["node", "server.js"]
''',

    "node_express": '''FROM node:{node_version}-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

FROM node:{node_version}-alpine
WORKDIR /app
ENV NODE_ENV=production
COPY --from=builder /app/node_modules ./node_modules
COPY . .
EXPOSE {port}
CMD ["node", "{entry_point}"]
''',

    "node_nestjs": '''FROM node:{node_version}-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:{node_version}-alpine
WORKDIR /app
ENV NODE_ENV=production
COPY --from=builder /app/dist ./dist
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/package*.json ./
EXPOSE {port}
CMD ["node", "dist/main.js"]
''',

    "python_fastapi": '''FROM python:{python_version}-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM python:{python_version}-slim
WORKDIR /app
COPY --from=builder /usr/local/lib/python{python_version_short}/site-packages /usr/local/lib/python{python_version_short}/site-packages
COPY . .
EXPOSE {port}
CMD ["uvicorn", "{entry_point}:app", "--host", "0.0.0.0", "--port", "{port}"]
''',

    "python_django": '''FROM python:{python_version}-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE {port}
CMD ["gunicorn", "{project_name}.wsgi:application", "--bind", "0.0.0.0:{port}"]
''',

    "python_flask": '''FROM python:{python_version}-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE {port}
CMD ["gunicorn", "{entry_point}:app", "--bind", "0.0.0.0:{port}"]
''',

    "java_spring": '''FROM eclipse-temurin:{java_version}-jdk-alpine AS builder
WORKDIR /app
COPY . .
RUN ./mvnw package -DskipTests

FROM eclipse-temurin:{java_version}-jre-alpine
WORKDIR /app
COPY --from=builder /app/target/*.jar app.jar
EXPOSE {port}
CMD ["java", "-jar", "app.jar"]
''',

    "generic": '''FROM {base_image}
WORKDIR /app
COPY . .
EXPOSE {port}
CMD ["{cmd}"]
''',
}


class DockerfileGenerator(BaseGenerator):
    """Generates Dockerfiles for each service in the architecture."""

    def generate(self) -> InfrastructureOutput:
        output = InfrastructureOutput()

        for name, svc in self.plan.service_map.services.items():
            if svc.service_type == ServiceType.DATABASE:
                continue  # Databases use pre-built images

            dockerfile = self._generate_for_service(name, svc)
            output.dockerfiles.append(dockerfile)
            output.add_file(dockerfile.dockerfile_path or f"Dockerfile.{name}", dockerfile.content)

        return output

    def _generate_for_service(self, name: str, svc) -> DockerfileSpec:
        """Generate a Dockerfile for a single service."""
        language = (svc.language or "node").lower()
        version = svc.runtime_version or self._default_version(language)
        port = svc.port or 3000
        entry_point = svc.framework or "main"

        template_key = self._pick_template(language, svc.framework)
        template = DOCKERFILE_TEMPLATES.get(template_key, DOCKERFILE_TEMPLATES["generic"])

        # Build template variables
        variables = {
            "node_version": version if language in ("node", "javascript", "typescript") else "20",
            "python_version": version if language == "python" else "3.12",
            "python_version_short": "3.12" if language == "python" else "3.12",
            "java_version": version if language == "java" else "21",
            "port": port,
            "entry_point": entry_point,
            "project_name": name,
            "base_image": self._base_image(language, version),
            "cmd": "npm start" if language in ("node", "javascript", "typescript") else "python main.py",
        }

        content = template.format(**variables)

        return DockerfileSpec(
            service_name=name,
            content=content,
            base_image=variables["base_image"],
            exposed_ports=[port],
            dockerfile_path=svc.dockerfile_path or f"Dockerfile.{name}",
        )

    def _pick_template(self, language: str, framework: str | None) -> str:
        """Pick the right Dockerfile template key."""
        fw = (framework or "").lower()
        if "next" in fw:
            return "node_nextjs"
        if "nest" in fw:
            return "node_nestjs"
        if "express" in fw or "fastify" in fw:
            return "node_express"
        if "fastapi" in fw:
            return "python_fastapi"
        if "django" in fw:
            return "python_django"
        if "flask" in fw:
            return "python_flask"
        if "spring" in fw:
            return "java_spring"
        # Fallback by language
        if language in ("node", "javascript", "typescript"):
            return "node_express"
        if language == "python":
            return "python_fastapi"
        if language == "java":
            return "java_spring"
        return "generic"

    def _base_image(self, language: str, version: str) -> str:
        """Return the base image for a language + version."""
        lang_key = language if language in BASE_IMAGES else "node"
        info = BASE_IMAGES[lang_key]
        return info["template"].format(version=version or info["default_version"])

    def _default_version(self, language: str) -> str:
        lang_key = language if language in BASE_IMAGES else "node"
        return BASE_IMAGES[lang_key]["default_version"]
