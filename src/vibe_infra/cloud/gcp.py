"""GCP deployment engine."""

from __future__ import annotations

from vibe_infra.models.architecture import ArchitecturePlan, DeploymentStrategy
from vibe_infra.models.cloud import CloudDeployment, GCPDeployment
from vibe_infra.models.service import ServiceType
from vibe_infra.cloud.base import BaseCloudEngine


class GCPEngine(BaseCloudEngine):
    """Generates GCP deployment configuration."""

    def generate(self) -> CloudDeployment:
        gcp = GCPDeployment(
            project_id="my-project",
            region="us-central1",
            zone="us-central1-a",
            machine_type=self._recommend_machine_type(),
            cloud_run=self.plan.strategy == DeploymentStrategy.SINGLE_VM,
        )

        if self.plan.strategy == DeploymentStrategy.KUBERNETES:
            gcp.gke_cluster = f"{self._project_slug()}-gke"

        for name, svc in self.plan.service_map.services.items():
            if svc.service_type == ServiceType.DATABASE:
                gcp.cloud_sql_tier = "db-f1-micro"

        deployment = CloudDeployment(
            provider="gcp",
            gcp=gcp,
            prerequisites=[
                "gcloud CLI installed and authenticated",
                "GCP project created",
                "Billing enabled",
                "Terraform >= 1.5 installed",
            ],
            estimated_setup_time="10-25 minutes",
            deployment_instructions=self._generate_instructions(gcp),
        )

        deployment.add_file("cloud/gcp/deploy.sh", self._generate_deploy_script(gcp))
        return deployment

    def _recommend_machine_type(self) -> str:
        num_services = len(self.plan.service_map.services)
        if num_services <= 2:
            return "e2-small"
        if num_services <= 5:
            return "e2-medium"
        return "e2-standard-2"

    def _project_slug(self) -> str:
        return "app"

    def _generate_instructions(self, gcp: GCPDeployment) -> str:
        return f"""GCP Deployment Instructions
============================

1. Prerequisites:
   - gcloud CLI installed: gcloud init
   - GCP project selected
   - Terraform >= 1.5 installed

2. Initialize Terraform:
   cd terraform && terraform init

3. Apply:
   terraform apply -auto-approve

4. Deploy to Cloud Run or GKE:
   cd ../cloud/gcp && bash deploy.sh

Region: {gcp.region}
Machine: {gcp.machine_type}
"""

    def _generate_deploy_script(self, gcp: GCPDeployment) -> str:
        return """#!/bin/bash
set -euo pipefail

echo "Deploying to GCP..."

# Build and push to Artifact Registry
for service in $(docker compose config --services); do
    docker build -t $service .
    docker tag $service:latest us-central1-docker.pkg.dev/PROJECT_ID/app/$service:latest
    docker push us-central1-docker.pkg.dev/PROJECT_ID/app/$service:latest
done

echo "Deployment complete!"
"""
