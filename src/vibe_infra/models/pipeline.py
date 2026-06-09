"""Pipeline context and result models — the orchestration layer."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from vibe_infra.models.project import ProjectBlueprint
from vibe_infra.models.architecture import ArchitecturePlan
from vibe_infra.models.infrastructure import InfrastructureOutput
from vibe_infra.models.security import SecurityOutput
from vibe_infra.models.validation import ValidationResult
from vibe_infra.models.cloud import CloudDeployment
from vibe_infra.models.cost import CostEstimate


class StageStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class PipelineStage(BaseModel):
    """A single stage in the pipeline."""

    name: str
    status: StageStatus = StageStatus.PENDING
    started_at: str | None = None
    finished_at: str | None = None
    error: str | None = None
    duration_seconds: float = 0.0


class PipelineContext(BaseModel):
    """Carries all data through the pipeline stages."""

    # Input
    source_path: str = ""
    project_name: str = ""

    # Stage results
    blueprint: ProjectBlueprint | None = None
    architecture: ArchitecturePlan | None = None
    infrastructure: InfrastructureOutput | None = None
    security: SecurityOutput | None = None
    validation: ValidationResult | None = None
    cloud_deployment: CloudDeployment | None = None
    cost_estimate: CostEstimate | None = None

    # Pipeline state
    stages: list[PipelineStage] = Field(default_factory=list)
    current_stage: str = ""
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

    # Configuration
    config: dict[str, Any] = Field(default_factory=dict)

    def get_stage(self, name: str) -> PipelineStage | None:
        for stage in self.stages:
            if stage.name == name:
                return stage
        return None

    def mark_stage_running(self, name: str) -> None:
        stage = self.get_stage(name)
        if stage:
            stage.status = StageStatus.RUNNING
        else:
            new_stage = PipelineStage(name=name, status=StageStatus.RUNNING)
            self.stages.append(new_stage)
        self.current_stage = name

    def mark_stage_completed(self, name: str) -> None:
        stage = self.get_stage(name)
        if stage:
            stage.status = StageStatus.COMPLETED

    def mark_stage_failed(self, name: str, error: str) -> None:
        stage = self.get_stage(name)
        if stage:
            stage.status = StageStatus.FAILED
            stage.error = error
        self.errors.append(f"[{name}] {error}")

    def mark_stage_skipped(self, name: str) -> None:
        stage = self.get_stage(name)
        if stage:
            stage.status = StageStatus.SKIPPED


class PipelineResult(BaseModel):
    """Final result of the entire pipeline run."""

    success: bool = False
    context: PipelineContext = Field(default_factory=PipelineContext)
    output_files: dict[str, str] = Field(
        default_factory=dict,
        description="filepath → content for all generated files",
    )
    summary: str = ""
    error: str | None = None

    class Config:
        extra = "allow"
