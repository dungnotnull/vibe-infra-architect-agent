"""Pipeline context — carries all data through the pipeline stages."""

from __future__ import annotations

from vibe_infra.models.pipeline import PipelineContext, PipelineResult, StageStatus
from vibe_infra.models.project import ProjectBlueprint
from vibe_infra.models.architecture import ArchitecturePlan
from vibe_infra.models.infrastructure import InfrastructureOutput
from vibe_infra.models.security import SecurityOutput
from vibe_infra.models.validation import ValidationResult
from vibe_infra.models.cloud import CloudDeployment
from vibe_infra.models.cost import CostEstimate


def create_context(source_path: str, project_name: str = "", config: dict | None = None) -> PipelineContext:
    """Create a fresh pipeline context."""
    return PipelineContext(
        source_path=source_path,
        project_name=project_name or "",
        config=config or {},
    )


def context_to_result(context: PipelineContext) -> PipelineResult:
    """Convert a pipeline context to a final result."""
    # Collect all generated files
    all_files: dict[str, str] = {}

    if context.infrastructure:
        all_files.update(context.infrastructure.files)
    if context.security:
        all_files.update(context.security.files)
    if context.cloud_deployment:
        all_files.update(context.cloud_deployment.files)

    # Determine success
    success = all(
        stage.status in (StageStatus.COMPLETED, StageStatus.SKIPPED)
        for stage in context.stages
    )

    # Build summary
    summary_parts = []
    if context.blueprint:
        summary_parts.append(f"Project: {context.blueprint.project_name} ({context.blueprint.project_type.value})")
        summary_parts.append(f"Frameworks: {', '.join(f.name for f in context.blueprint.frameworks)}")
    if context.architecture:
        summary_parts.append(f"Strategy: {context.architecture.strategy.value}")
        summary_parts.append(f"Services: {len(context.architecture.service_map.services)}")
    if context.cost_estimate:
        summary_parts.append(f"Estimated monthly cost: ${context.cost_estimate.total_monthly_cost:.2f}")
    summary_parts.append(f"Files generated: {len(all_files)}")

    return PipelineResult(
        success=success,
        context=context,
        output_files=all_files,
        summary="\n".join(summary_parts),
        error=context.errors[0] if context.errors else None,
    )
