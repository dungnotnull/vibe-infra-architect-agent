"""Core data models for the Vibe Infra Architect Agent.

All models use Pydantic v2 for validation, serialization, and schema generation.
"""

from __future__ import annotations

from vibe_infra.models.project import (
    ProjectBlueprint,
    FrameworkInfo,
    RuntimeInfo,
    DatabaseInfo,
    DependencyInfo,
    ProjectType,
)
from vibe_infra.models.service import (
    Service,
    ServiceType,
    ServiceDependency,
    ServiceMap,
)
from vibe_infra.models.architecture import (
    ArchitecturePlan,
    DeploymentStrategy,
    NetworkTopology,
    DependencyGraph,
)
from vibe_infra.models.infrastructure import (
    InfrastructureOutput,
    DockerfileSpec,
    DockerComposeSpec,
    NginxSpec,
    CICDSpec,
    TerraformSpec,
    AnsibleSpec,
)
from vibe_infra.models.security import (
    SecurityOutput,
    SSLConfig,
    SecretsConfig,
    FirewallConfig,
    SecurityChecklist,
)
from vibe_infra.models.validation import (
    ValidationResult,
    ValidationCheck,
    ValidationStatus,
)
from vibe_infra.models.cloud import (
    CloudDeployment,
    AWSDeployment,
    GCPDeployment,
    AzureDeployment,
)
from vibe_infra.models.cost import (
    CostEstimate,
    ResourceCost,
    CostRecommendation,
)
from vibe_infra.models.pipeline import (
    PipelineContext,
    PipelineResult,
    PipelineStage,
    StageStatus,
)

__all__ = [
    "ProjectBlueprint", "FrameworkInfo", "RuntimeInfo", "DatabaseInfo",
    "DependencyInfo", "ProjectType",
    "Service", "ServiceType", "ServiceDependency", "ServiceMap",
    "ArchitecturePlan", "DeploymentStrategy", "NetworkTopology", "DependencyGraph",
    "InfrastructureOutput", "DockerfileSpec", "DockerComposeSpec", "NginxSpec",
    "CICDSpec", "TerraformSpec", "AnsibleSpec",
    "SecurityOutput", "SSLConfig", "SecretsConfig", "FirewallConfig", "SecurityChecklist",
    "ValidationResult", "ValidationCheck", "ValidationStatus",
    "CloudDeployment", "AWSDeployment", "GCPDeployment", "AzureDeployment",
    "CostEstimate", "ResourceCost", "CostRecommendation",
    "PipelineContext", "PipelineResult", "PipelineStage", "StageStatus",
]
