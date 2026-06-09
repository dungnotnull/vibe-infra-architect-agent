"""Cloud deployment models — the output of Layer 6 (Cloud Deployment Engine)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class AWSDeployment(BaseModel):
    """AWS-specific deployment configuration."""

    region: str = "us-east-1"
    instance_type: str = "t3.medium"
    vpc_cidr: str = "10.0.0.0/16"
    availability_zones: list[str] = Field(default_factory=lambda: ["us-east-1a", "us-east-1b"])
    ecs_cluster: str | None = None
    eks_cluster: str | None = None
    rds_instance_class: str | None = None
    s3_buckets: list[str] = Field(default_factory=list)
    load_balancer_type: str = "application"


class GCPDeployment(BaseModel):
    """GCP-specific deployment configuration."""

    project_id: str = ""
    region: str = "us-central1"
    zone: str = "us-central1-a"
    machine_type: str = "e2-medium"
    cloud_run: bool = False
    gke_cluster: str | None = None
    cloud_sql_tier: str | None = None


class AzureDeployment(BaseModel):
    """Azure-specific deployment configuration."""

    subscription_id: str = ""
    resource_group: str = ""
    region: str = "eastus"
    vm_size: str = "Standard_D2s_v3"
    aks_cluster: str | None = None
    app_service_plan: str | None = None


class CloudDeployment(BaseModel):
    """Complete cloud deployment plan — Layer 6 result."""

    provider: str = Field(description="aws | gcp | azure | digitalocean")
    aws: AWSDeployment | None = None
    gcp: GCPDeployment | None = None
    azure: AzureDeployment | None = None

    deployment_instructions: str = ""
    estimated_setup_time: str = ""
    prerequisites: list[str] = Field(default_factory=list)

    # Generated files
    files: dict[str, str] = Field(default_factory=dict)

    def add_file(self, path: str, content: str) -> None:
        self.files[path] = content

    class Config:
        extra = "allow"
