"""Tests for data models."""

from vibe_infra.models.project import ProjectBlueprint, ProjectType, FrameworkInfo, RuntimeInfo
from vibe_infra.models.service import Service, ServiceType, ServiceMap
from vibe_infra.models.architecture import ArchitecturePlan, DeploymentStrategy
from vibe_infra.models.pipeline import PipelineContext, PipelineResult, StageStatus


def test_project_blueprint_defaults():
    bp = ProjectBlueprint()
    assert bp.project_type == ProjectType.UNKNOWN
    assert bp.confidence == 0.0
    assert bp.frameworks == []
    assert bp.databases == []


def test_service_map():
    sm = ServiceMap()
    svc = Service(name="app", service_type=ServiceType.API, port=3000)
    sm.add_service(svc)
    assert "app" in sm.services
    assert sm.get_service("app") is not None
    assert sm.get_service("nonexistent") is None


def test_architecture_plan_defaults():
    plan = ArchitecturePlan()
    assert plan.strategy == DeploymentStrategy.DOCKER_COMPOSE
    assert len(plan.service_map.services) == 0


def test_pipeline_context():
    ctx = PipelineContext(source_path="/test", project_name="test")
    assert ctx.source_path == "/test"
    assert ctx.project_name == "test"
    assert ctx.blueprint is None
    assert ctx.stages == []


def test_pipeline_context_stage_tracking():
    ctx = PipelineContext(source_path="/test")
    ctx.mark_stage_running("test_stage")
    stage = ctx.get_stage("test_stage")
    assert stage is not None
    assert stage.status == StageStatus.RUNNING
    ctx.mark_stage_completed("test_stage")
    assert ctx.get_stage("test_stage").status == StageStatus.COMPLETED
