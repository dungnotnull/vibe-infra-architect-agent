"""Azure deployment engine."""

from __future__ import annotations

from vibe_infra.models.architecture import ArchitecturePlan, DeploymentStrategy
from vibe_infra.models.cloud import CloudDeployment, AzureDeployment
from vibe_infra.models.service import ServiceType
from vibe_infra.cloud.base import BaseCloudEngine


class AzureEngine(BaseCloudEngine):
    """Generates Azure deployment configuration."""

    def generate(self) -> CloudDeployment:
        azure = AzureDeployment(
            resource_group=f"{self._project_slug()}-rg",
            region="eastus",
            vm_size=self._recommend_vm_size(),
        )

        if self.plan.strategy == DeploymentStrategy.KUBERNETES:
            azure.aks_cluster = f"{self._project_slug()}-aks"

        deployment = CloudDeployment(
            provider="azure",
            azure=azure,
            prerequisites=[
                "Azure CLI installed: az login",
                "Azure subscription active",
                "Terraform >= 1.5 installed",
            ],
            estimated_setup_time="15-30 minutes",
            deployment_instructions=self._generate_instructions(azure),
        )

        deployment.add_file("cloud/azure/deploy.sh", self._generate_deploy_script(azure))
        return deployment

    def _recommend_vm_size(self) -> str:
        num_services = len(self.plan.service_map.services)
        if num_services <= 2:
            return "Standard_B2s"
        if num_services <= 5:
            return "Standard_D2s_v3"
        return "Standard_D4s_v3"

    def _project_slug(self) -> str:
        return "app"

    def _generate_instructions(self, azure: AzureDeployment) -> str:
        return f"""Azure Deployment Instructions
==============================

1. Prerequisites:
   - Azure CLI: az login
   - Terraform >= 1.5 installed

2. Initialize Terraform:
   cd terraform && terraform init

3. Apply:
   terraform apply -auto-approve

4. Deploy services:
   cd ../cloud/azure && bash deploy.sh

Region: {azure.region}
VM Size: {azure.vm_size}
"""

    def _generate_deploy_script(self, azure: AzureDeployment) -> str:
        return """#!/bin/bash
set -euo pipefail

echo "Deploying to Azure..."

# Login to ACR
az acr login --name appregistry

# Build and push
for service in $(docker compose config --services); do
    docker build -t $service .
    docker tag $service:latest appregistry.azurecr.io/$service:latest
    docker push appregistry.azurecr.io/$service:latest
done

echo "Deployment complete!"
"""
