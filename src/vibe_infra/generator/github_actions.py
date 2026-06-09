"""GitHub Actions CI/CD pipeline generator."""

from __future__ import annotations

from vibe_infra.models.architecture import ArchitecturePlan
from vibe_infra.models.infrastructure import CICDSpec, InfrastructureOutput
from vibe_infra.models.service import ServiceType
from vibe_infra.generator.base import BaseGenerator


class GitHubActionsGenerator(BaseGenerator):
    """Generates GitHub Actions CI/CD pipeline."""

    def generate(self) -> InfrastructureOutput:
        output = InfrastructureOutput()

        app_services = [
            name for name, svc in self.plan.service_map.services.items()
            if svc.service_type not in (ServiceType.DATABASE,)
        ]

        pipeline = self._build_pipeline(app_services)
        output.cicd = pipeline
        output.add_file(".github/workflows/ci-cd.yml", pipeline.content)
        return output

    def _build_pipeline(self, app_services: list[str]) -> CICDSpec:
        stages = ["lint", "test", "build", "deploy"]
        triggers = ["push", "pull_request"]

        matrix = ", ".join(app_services) if app_services else "app"

        content = """name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

env:
  REGISTRY: ghcr.io
  IMAGE_PREFIX: ${image_prefix}

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "20"
      - run: npm ci
      - run: npm run lint

  test:
    runs-on: ubuntu-latest
    needs: lint
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "20"
      - run: npm ci
      - run: npm test

  build:
    runs-on: ubuntu-latest
    needs: test
    strategy:
      matrix:
        service: [""" + matrix + """]
    steps:
      - uses: actions/checkout@v4
      - uses: docker/setup-buildx-action@v3
      - uses: docker/login-action@v3
        with:
          registry: ${env_registry}
          username: ${github_actor}
          password: ${secrets_token}
      - uses: docker/build-push-action@v5
        with:
          context: .
          file: ./Dockerfile.${matrix_service}
          push: true
          tags: ${env_registry}/${image_prefix}/${matrix_service}:${github_sha}

  deploy:
    runs-on: ubuntu-latest
    needs: build
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v4
      - name: Deploy
        run: echo "Deploy step - customize for your cloud provider"
"""
        # Replace placeholders with GitHub Actions syntax
        content = content.replace("${image_prefix}", "${{ github.repository }}")
        content = content.replace("${env_registry}", "${{ env.REGISTRY }}")
        content = content.replace("${github_actor}", "${{ github.actor }}")
        content = content.replace("${secrets_token}", "${{ secrets.GITHUB_TOKEN }}")
        content = content.replace("${matrix_service}", "${{ matrix.service }}")
        content = content.replace("${github_sha}", "${{ github.sha }}")

        return CICDSpec(
            platform="github_actions",
            content=content,
            stages=stages,
            triggers=triggers,
        )

