"""Cost estimation engine — calculates estimated monthly costs with real pricing data and scaling recommendations."""

from __future__ import annotations

from vibe_infra.models.architecture import ArchitecturePlan, DeploymentStrategy
from vibe_infra.models.cost import CostEstimate, ResourceCost, CostRecommendation
from vibe_infra.models.service import ServiceType
from vibe_infra.cost.base import BaseCostEstimator


# AWS pricing (USD/month, on-demand, us-east-1)
AWS_PRICING = {
    "compute": {
        "t3.micro": 7.59, "t3.small": 15.06, "t3.medium": 30.13,
        "t3.large": 60.25, "t3.xlarge": 120.50, "t3.2xlarge": 241.00,
        "c6g.large": 61.02, "c6g.xlarge": 122.04, "m6g.large": 69.35,
        "r6g.large": 91.93,
    },
    "fargate_cpu_per_hour": 0.04048,
    "fargate_memory_per_gb_hour": 0.004445,
    "rds": {
        "db.t3.micro": 12.41, "db.t3.small": 24.82, "db.t3.medium": 49.64,
        "db.t3.large": 99.27, "db.r6g.large": 127.54, "db.r6g.xlarge": 255.09,
    },
    "elasticache": {
        "cache.t3.micro": 12.41, "cache.t3.small": 24.82, "cache.t3.medium": 49.64,
    },
    "alb_per_hour": 0.0225,
    "alb_per_lcu_hour": 0.008,
    "nat_gateway_per_hour": 0.045,
    "nat_gateway_per_gb": 0.045,
    "ebs_gp3_per_gb": 0.08,
    "s3_per_gb": 0.023,
    "cloudfront_per_gb": 0.085,
    "data_transfer_per_gb": 0.09,
}

GCP_PRICING = {
    "compute": {
        "e2-micro": 6.11, "e2-small": 12.22, "e2-medium": 24.43,
        "e2-standard-2": 69.78, "e2-standard-4": 139.56,
        "n2-standard-2": 75.47, "n2-standard-4": 150.94,
    },
    "cloud_sql": {
        "db-f1-micro": 7.68, "db-g1-small": 26.33, "db-custom-1-3840": 34.87,
    },
    "cloud_run_per_vcpu_hour": 0.024,
    "cloud_run_per_gb_hour": 0.00290,
    "load_balancer_per_hour": 0.025,
    "persistent_disk_per_gb": 0.04,
}

AZURE_PRICING = {
    "compute": {
        "Standard_B2s": 15.11, "Standard_D2s_v3": 61.32, "Standard_D4s_v3": 122.64,
        "Standard_D8s_v3": 245.28,
    },
    "sql_database": {
        "S1": 40.96, "S2": 123.29, "S3": 245.79, "P1": 465.00,
    },
    "app_service": {
        "B1": 10.95, "S1": 32.85, "P1v3": 109.50,
    },
}

DATABASE_PRICING = {
    "postgresql": {"small": 24.82, "medium": 49.64, "large": 99.27},
    "mysql": {"small": 24.82, "medium": 49.64, "large": 99.27},
    "mongodb": {"small": 30.00, "medium": 75.00, "large": 180.00},
    "redis": {"small": 12.41, "medium": 24.82, "large": 99.27},
    "elasticsearch": {"small": 35.00, "medium": 100.00, "large": 300.00},
    "mariadb": {"small": 24.82, "medium": 49.64, "large": 99.27},
}


class CostEstimator(BaseCostEstimator):
    """Estimates monthly infrastructure costs with detailed breakdowns and recommendations."""

    def estimate(self) -> CostEstimate:
        resources: list[ResourceCost] = []
        recommendations: list[CostRecommendation] = []

        provider = "aws"  # Default
        db_size = self._estimate_db_size()

        # Compute costs
        compute_resources = self._estimate_compute(provider)
        resources.extend(compute_resources)

        # Database costs
        db_resources = self._estimate_databases(provider, db_size)
        resources.extend(db_resources)

        # Network costs
        net_resources = self._estimate_networking(provider)
        resources.extend(net_resources)

        # Storage costs
        storage_resources = self._estimate_storage(provider)
        resources.extend(storage_resources)

        # Observability costs
        obs_resources = self._estimate_observability(provider)
        resources.extend(obs_resources)

        # Generate recommendations
        recommendations = self._generate_recommendations(resources, provider)

        estimate = CostEstimate(
            provider=provider,
            resources=resources,
            confidence=0.80,
            recommendations=recommendations,
        )
        estimate.compute_totals()
        return estimate

    def _estimate_compute(self, provider: str) -> list[ResourceCost]:
        resources = []
        num_app = sum(
            1 for s in self.plan.service_map.services.values()
            if s.service_type not in (ServiceType.DATABASE, ServiceType.CACHE)
        )
        num_app = max(1, num_app)

        if self.plan.strategy == DeploymentStrategy.KUBERNETES:
            # EKS worker nodes
            resources.append(ResourceCost(
                resource_name=f"K8s Worker Nodes ({num_app}x t3.medium)",
                resource_type="compute",
                provider=provider,
                monthly_cost=AWS_PRICING["compute"]["t3.medium"] * max(2, num_app),
                details={"type": "eks_node", "count": max(2, num_app)},
            ))
            resources.append(ResourceCost(
                resource_name="EKS Control Plane",
                resource_type="compute",
                provider=provider,
                monthly_cost=73.00,
                details={"type": "eks_control_plane"},
            ))
        elif self.plan.strategy == DeploymentStrategy.SINGLE_VM:
            instance = "t3.small" if num_app <= 1 else "t3.medium"
            resources.append(ResourceCost(
                resource_name=f"EC2 Instance ({instance})",
                resource_type="compute",
                provider=provider,
                monthly_cost=AWS_PRICING["compute"][instance],
                details={"type": "ec2", "instance_type": instance},
            ))
        else:
            # ECS Fargate
            vcpu = 0.5 * num_app
            memory_gb = 1.0 * num_app
            hours = 730
            fargate_cost = (vcpu * AWS_PRICING["fargate_cpu_per_hour"] + memory_gb * AWS_PRICING["fargate_memory_per_gb_hour"]) * hours
            resources.append(ResourceCost(
                resource_name=f"ECS Fargate ({num_app} tasks)",
                resource_type="compute",
                provider=provider,
                monthly_cost=round(fargate_cost, 2),
                details={"type": "fargate", "tasks": num_app, "vcpu": vcpu, "memory_gb": memory_gb},
            ))

        return resources

    def _estimate_databases(self, provider: str, db_size: str) -> list[ResourceCost]:
        resources = []
        for name, svc in self.plan.service_map.services.items():
            if svc.service_type == ServiceType.DATABASE:
                pricing = DATABASE_PRICING.get(name, DATABASE_PRICING["postgresql"])
                cost = pricing.get(db_size, pricing["small"])
                resources.append(ResourceCost(
                    resource_name=f"Database ({name})",
                    resource_type="database",
                    provider=provider,
                    monthly_cost=cost,
                    details={"engine": name, "tier": db_size},
                ))
        return resources

    def _estimate_networking(self, provider: str) -> list[ResourceCost]:
        resources = []
        resources.append(ResourceCost(
            resource_name="Application Load Balancer",
            resource_type="network",
            provider=provider,
            monthly_cost=round(AWS_PRICING["alb_per_hour"] * 730, 2),
            details={"type": "alb"},
        ))

        # NAT Gateway
        resources.append(ResourceCost(
            resource_name="NAT Gateway",
            resource_type="network",
            provider=provider,
            monthly_cost=round(AWS_PRICING["nat_gateway_per_hour"] * 730, 2),
            details={"type": "nat_gateway"},
        ))

        # SSL Certificate (free with ACM)
        resources.append(ResourceCost(
            resource_name="SSL Certificate (ACM)",
            resource_type="network",
            provider=provider,
            monthly_cost=0.0,
            details={"type": "ssl", "provider": "acm"},
        ))

        return resources

    def _estimate_storage(self, provider: str) -> list[ResourceCost]:
        resources = []
        # EBS for compute
        resources.append(ResourceCost(
            resource_name="EBS Storage (50 GB gp3)",
            resource_type="storage",
            provider=provider,
            monthly_cost=round(50 * AWS_PRICING["ebs_gp3_per_gb"], 2),
            details={"size_gb": 50, "type": "gp3"},
        ))

        # S3 for static assets/backups
        resources.append(ResourceCost(
            resource_name="S3 Storage (10 GB)",
            resource_type="storage",
            provider=provider,
            monthly_cost=round(10 * AWS_PRICING["s3_per_gb"], 2),
            details={"size_gb": 10, "type": "s3"},
        ))

        return resources

    def _estimate_observability(self, provider: str) -> list[ResourceCost]:
        resources = []
        # CloudWatch logs
        resources.append(ResourceCost(
            resource_name="CloudWatch Logs (5 GB ingestion)",
            resource_type="observability",
            provider=provider,
            monthly_cost=2.50,
            details={"type": "cloudwatch_logs"},
        ))

        # CloudWatch metrics
        resources.append(ResourceCost(
            resource_name="CloudWatch Metrics",
            resource_type="observability",
            provider=provider,
            monthly_cost=3.00,
            details={"type": "cloudwatch_metrics"},
        ))

        return resources

    def _estimate_db_size(self) -> str:
        num_dbs = sum(
            1 for s in self.plan.service_map.services.values()
            if s.service_type == ServiceType.DATABASE
        )
        if num_dbs == 0:
            return "small"
        if num_dbs <= 1:
            return "small"
        if num_dbs <= 3:
            return "medium"
        return "large"

    def _generate_recommendations(self, resources: list[ResourceCost], provider: str) -> list[CostRecommendation]:
        recommendations = []
        total = sum(r.monthly_cost for r in resources)

        # Reserved Instances
        compute_cost = sum(r.monthly_cost for r in resources if r.resource_type == "compute")
        if compute_cost > 50:
            recommendations.append(CostRecommendation(
                title="Use Reserved Instances for steady-state workloads",
                description="Reserved Instances offer up to 72% savings for 1-year or 3-year commitments on compute.",
                potential_savings=round(compute_cost * 0.4, 2),
                effort="low",
                risk="low",
            ))

        # Spot Instances
        recommendations.append(CostRecommendation(
            title="Consider Spot Instances for batch/cron workloads",
            description="Spot Instances offer up to 90% savings for fault-tolerant workloads.",
            potential_savings=round(compute_cost * 0.6, 2),
            effort="medium",
            risk="medium",
        ))

        # Right-sizing
        recommendations.append(CostRecommendation(
            title="Right-size instances based on utilization",
            description="Monitor CPU/memory utilization and downgrade underused instances.",
            potential_savings=round(compute_cost * 0.3, 2),
            effort="low",
            risk="low",
        ))

        # Graviton/ARM
        recommendations.append(CostRecommendation(
            title="Consider Graviton (ARM) instances for better price-performance",
            description="ARM-based instances offer up to 40% better price-performance for compatible workloads.",
            potential_savings=round(compute_cost * 0.2, 2),
            effort="medium",
            risk="medium",
        ))

        # Savings Plans
        if total > 100:
            recommendations.append(CostRecommendation(
                title="Purchase Compute Savings Plans",
                description="Savings Plans offer flexible savings across EC2, Fargate, and Lambda.",
                potential_savings=round(total * 0.2, 2),
                effort="low",
                risk="low",
            ))

        # Storage tiering
        storage_cost = sum(r.monthly_cost for r in resources if r.resource_type == "storage")
        if storage_cost > 5:
            recommendations.append(CostRecommendation(
                title="Implement S3 lifecycle policies",
                description="Move infrequently accessed data to cheaper storage tiers.",
                potential_savings=round(storage_cost * 0.4, 2),
                effort="low",
                risk="low",
            ))

        # Auto Scaling
        recommendations.append(CostRecommendation(
            title="Enable Auto Scaling for variable workloads",
            description="Auto Scaling adjusts capacity based on demand, reducing idle costs.",
            potential_savings=round(compute_cost * 0.25, 2),
            effort="medium",
            risk="low",
        ))

        return recommendations
