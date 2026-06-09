"""Tests for the pipeline orchestrator."""

from vibe_infra.pipeline.orchestrator import Orchestrator
from vibe_infra.pipeline.context import create_context, context_to_result
from vibe_infra.models.pipeline import PipelineResult, StageStatus


def test_orchestrator_initialization():
    orch = Orchestrator(source_path=".", project_name="test")
    assert orch.source_path == "."
    assert orch.project_name == "test"


def test_pipeline_context_creation():
    ctx = create_context("/test", "test-project")
    assert ctx.source_path == "/test"
    assert ctx.project_name == "test-project"


def test_pipeline_result_creation():
    result = PipelineResult(success=True)
    assert result.success is True
    assert result.output_files == {}
