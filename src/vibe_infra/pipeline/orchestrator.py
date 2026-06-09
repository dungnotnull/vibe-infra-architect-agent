"""Pipeline Orchestrator — wires all 8 layers together end-to-end."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from vibe_infra.models.pipeline import PipelineContext, PipelineResult, StageStatus
from vibe_infra.models.infrastructure import InfrastructureOutput
from vibe_infra.pipeline.context import create_context, context_to_result

# Layer 1: Repository Intelligence
from vibe_infra.scanner.composer import ScannerComposer

# Layer 2: Architecture Planner
from vibe_infra.planner.architecture_planner import ArchitecturePlanner

# Layer 3: Infrastructure Generator
from vibe_infra.generator.dockerfile import DockerfileGenerator
from vibe_infra.generator.docker_compose import DockerComposeGenerator
from vibe_infra.generator.nginx import NginxGenerator
from vibe_infra.generator.github_actions import GitHubActionsGenerator
from vibe_infra.generator.terraform import TerraformGenerator
from vibe_infra.generator.ansible import AnsibleGenerator

# Layer 4: Security Engine
from vibe_infra.security.engine import SecurityEngine

# Layer 5: Validation Sandbox
from vibe_infra.validator.sandbox import ValidationSandbox

# Layer 6: Cloud Deployment Engine
from vibe_infra.cloud.aws import AWSEngine
from vibe_infra.cloud.gcp import GCPEngine
from vibe_infra.cloud.azure import AzureEngine

# Layer 7: Cost Optimization Engine
from vibe_infra.cost.estimator import CostEstimator

# Layer 8: Knowledge Brain
from vibe_infra.knowledge.store import KnowledgeStore, DEFAULT_KNOWLEDGE

logger = logging.getLogger(__name__)

# Stage names
STAGE_SCAN = "repository_intelligence"
STAGE_PLAN = "architecture_planning"
STAGE_GENERATE = "infrastructure_generation"
STAGE_SECURITY = "security_engine"
STAGE_VALIDATE = "validation_sandbox"
STAGE_CLOUD = "cloud_deployment"
STAGE_COST = "cost_optimization"
STAGE_KNOWLEDGE = "knowledge_brain"


class Orchestrator:
    """End-to-end pipeline orchestrator.

    Wires all 8 layers together:
    1. Repository Intelligence → ProjectBlueprint
    2. Architecture Planner → ArchitecturePlan
    3. Infrastructure Generator → InfrastructureOutput
    4. Security Engine → SecurityOutput
    5. Validation Sandbox → ValidationResult
    6. Cloud Deployment Engine → CloudDeployment
    7. Cost Optimization Engine → CostEstimate
    8. Knowledge Brain → enrichment
    """

    def __init__(
        self,
        source_path: str,
        project_name: str = "",
        cloud_provider: str = "aws",
        config: dict[str, Any] | None = None,
    ) -> None:
        self.source_path = source_path
        self.project_name = project_name
        self.cloud_provider = cloud_provider
        self.config = config or {}

        # Initialize context
        self.context = create_context(source_path, project_name, self.config)

        # Initialize knowledge store
        self.knowledge = KnowledgeStore()
        self._seed_knowledge()

    def run(self) -> PipelineResult:
        """Run the full pipeline end-to-end."""
        logger.info("Starting pipeline for: %s", self.source_path)

        # Stage 1: Repository Intelligence
        self._run_stage(STAGE_SCAN, self._scan)

        # Stage 2: Architecture Planning
        self._run_stage(STAGE_PLAN, self._plan)

        # Stage 3: Infrastructure Generation
        self._run_stage(STAGE_GENERATE, self._generate)

        # Stage 4: Security Engine
        self._run_stage(STAGE_SECURITY, self._secure)

        # Stage 5: Validation Sandbox
        self._run_stage(STAGE_VALIDATE, self._validate)

        # Stage 6: Cloud Deployment
        self._run_stage(STAGE_CLOUD, self._deploy)

        # Stage 7: Cost Optimization
        self._run_stage(STAGE_COST, self._estimate_cost)

        # Stage 8: Knowledge Brain enrichment
        self._run_stage(STAGE_KNOWLEDGE, self._enrich)

        result = context_to_result(self.context)
        logger.info(
            "Pipeline complete: success=%s, files=%d",
            result.success,
            len(result.output_files),
        )
        return result

    def _run_stage(self, stage_name: str, stage_fn) -> None:
        """Execute a single pipeline stage with error handling."""
        self.context.mark_stage_running(stage_name)
        try:
            stage_fn()
            self.context.mark_stage_completed(stage_name)
            logger.info("Stage completed: %s", stage_name)
        except Exception as e:
            self.context.mark_stage_failed(stage_name, str(e))
            logger.error("Stage failed: %s — %s", stage_name, e)

    # ── Stage Implementations ──────────────────────────────────────────

    def _scan(self) -> None:
        """Layer 1: Repository Intelligence."""
        scanner = ScannerComposer(Path(self.source_path))
        blueprint = scanner.scan()
        self.context.blueprint = blueprint
        logger.info(
            "Scanned: %s (type=%s, frameworks=%d, confidence=%.1f)",
            blueprint.project_name,
            blueprint.project_type.value,
            len(blueprint.frameworks),
            blueprint.confidence,
        )

    def _plan(self) -> None:
        """Layer 2: Architecture Planning."""
        if not self.context.blueprint:
            raise ValueError("No blueprint available — scan stage must run first")
        planner = ArchitecturePlanner(self.context.blueprint)
        plan = planner.plan()
        self.context.architecture = plan
        logger.info(
            "Planned: strategy=%s, services=%d",
            plan.strategy.value,
            len(plan.service_map.services),
        )

    def _generate(self) -> None:
        """Layer 3: Infrastructure Generation."""
        if not self.context.architecture:
            raise ValueError("No architecture plan available — plan stage must run first")

        plan = self.context.architecture
        output = InfrastructureOutput()

        # Generate Dockerfiles
        dockerfile_gen = DockerfileGenerator(plan)
        df_output = dockerfile_gen.generate()
        output.dockerfiles = df_output.dockerfiles
        output.files.update(df_output.files)

        # Generate Docker Compose
        compose_gen = DockerComposeGenerator(plan)
        compose_output = compose_gen.generate()
        output.docker_compose = compose_output.docker_compose
        output.files.update(compose_output.files)

        # Generate Nginx config
        nginx_gen = NginxGenerator(plan)
        nginx_output = nginx_gen.generate()
        output.nginx = nginx_output.nginx
        output.files.update(nginx_output.files)

        # Generate CI/CD
        cicd_gen = GitHubActionsGenerator(plan)
        cicd_output = cicd_gen.generate()
        output.cicd = cicd_output.cicd
        output.files.update(cicd_output.files)

        # Generate Terraform
        tf_gen = TerraformGenerator(plan)
        tf_output = tf_gen.generate()
        output.terraform = tf_output.terraform
        output.files.update(tf_output.files)

        # Generate Ansible
        ansible_gen = AnsibleGenerator(plan)
        ansible_output = ansible_gen.generate()
        output.ansible = ansible_output.ansible
        output.files.update(ansible_output.files)

        self.context.infrastructure = output
        logger.info("Generated: %d files", len(output.files))

    def _secure(self) -> None:
        """Layer 4: Security Engine."""
        if not self.context.architecture or not self.context.infrastructure:
            raise ValueError("Architecture and infrastructure must be generated first")

        engine = SecurityEngine(self.context.architecture, self.context.infrastructure, self.context.blueprint)
        security_output = engine.generate()
        self.context.security = security_output
        logger.info(
            "Secured: SSL=%s, secrets=%d, checklist=%d items",
            security_output.ssl.enabled,
            len(security_output.secrets.secrets),
            len(security_output.checklist.items),
        )

    def _validate(self) -> None:
        """Layer 5: Validation Sandbox."""
        if not self.context.infrastructure:
            raise ValueError("Infrastructure must be generated first")

        sandbox = ValidationSandbox(self.context.architecture)
        result = sandbox.validate(self.context.infrastructure)
        self.context.validation = result
        logger.info(
            "Validated: overall=%s, checks=%d",
            result.overall.value,
            len(result.checks),
        )

    def _deploy(self) -> None:
        """Layer 6: Cloud Deployment Engine."""
        if not self.context.architecture:
            raise ValueError("Architecture plan must be available first")

        provider = self.cloud_provider.lower()
        if provider == "aws":
            engine = AWSEngine(self.context.architecture)
        elif provider == "gcp":
            engine = GCPEngine(self.context.architecture)
        elif provider == "azure":
            engine = AzureEngine(self.context.architecture)
        else:
            logger.warning("Unknown cloud provider '%s', defaulting to AWS", provider)
            engine = AWSEngine(self.context.architecture)

        deployment = engine.generate()
        self.context.cloud_deployment = deployment
        logger.info("Cloud deployment: provider=%s", deployment.provider)

    def _estimate_cost(self) -> None:
        """Layer 7: Cost Optimization Engine."""
        if not self.context.architecture:
            raise ValueError("Architecture plan must be available first")

        estimator = CostEstimator(self.context.architecture)
        estimate = estimator.estimate()
        self.context.cost_estimate = estimate
        logger.info(
            "Cost estimate: $%.2f/month, $%.2f/year",
            estimate.total_monthly_cost,
            estimate.total_yearly_cost,
        )

    def _enrich(self) -> None:
        """Layer 8: Knowledge Brain enrichment."""
        # Store the pipeline results as knowledge
        if self.context.blueprint:
            self.knowledge.store(
                key=f"project.{self.context.blueprint.project_name}",
                value={
                    "type": self.context.blueprint.project_type.value,
                    "frameworks": [f.name for f in self.context.blueprint.frameworks],
                    "databases": [db.engine for db in self.context.blueprint.databases],
                },
                source="pipeline_scan",
            )

        if self.context.architecture:
            self.knowledge.store(
                key=f"architecture.{self.context.blueprint.project_name}",
                value={
                    "strategy": self.context.architecture.strategy.value,
                    "services": list(self.context.architecture.service_map.services.keys()),
                },
                source="pipeline_plan",
            )

        logger.info("Knowledge enrichment complete")

    def _seed_knowledge(self) -> None:
        """Seed the knowledge store with default knowledge."""
        for key, value in DEFAULT_KNOWLEDGE.items():
            self.knowledge.store(key=key, value=value, source="default")
        logger.debug("Seeded %d knowledge entries", len(DEFAULT_KNOWLEDGE))



