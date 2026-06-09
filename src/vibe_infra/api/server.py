"""API server — FastAPI-based REST API for programmatic access.

Provides endpoints for:
- Project analysis and infrastructure generation
- Team and user management
- Audit log access
- Pipeline execution
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from vibe_infra.config import VibeInfraConfig
from vibe_infra.pipeline.orchestrator import Orchestrator
from vibe_infra.pipeline.context import context_to_result
from vibe_infra.enterprise.rbac import RBACManager
from vibe_infra.enterprise.audit import AuditLogger
from vibe_infra.enterprise.team import TeamManager
from vibe_infra.enterprise.models import Role

logger = logging.getLogger(__name__)


def create_api_app():
    """Create and configure the FastAPI application."""
    from fastapi import FastAPI, HTTPException, Depends
    from fastapi.middleware.cors import CORSMiddleware

    app = FastAPI(
        title="Vibe Infra Architect API",
        description="AI Infrastructure Architect + Deployment Copilot",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    rbac = RBACManager()
    audit = AuditLogger()
    teams = TeamManager()

    # ── Health ──────────────────────────────────────────────────

    @app.get("/health")
    async def health():
        return {"status": "ok", "version": "0.1.0"}

    # ── Projects ─────────────────────────────────────────────────

    @app.post("/api/v1/analyze")
    async def analyze_project(source_path: str, project_name: str = ""):
        """Analyze a repository and return the project blueprint."""
        audit.log("project.analyze", user_email="api", resource_type="project", resource_id=source_path)
        try:
            orchestrator = Orchestrator(source_path=source_path, project_name=project_name)
            result = orchestrator.run()
            return {
                "success": result.success,
                "summary": result.summary,
                "files": list(result.output_files.keys()),
                "errors": result.context.errors,
                "stages": [
                    {"name": s.name, "status": s.status.value}
                    for s in result.context.stages
                ],
            }
        except Exception as e:
            audit.log("project.analyze", user_email="api", success=False, error_message=str(e))
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/v1/generate")
    async def generate_infrastructure(
        source_path: str,
        project_name: str = "",
        cloud_provider: str = "aws",
    ):
        """Generate infrastructure for a project."""
        audit.log(
            "project.generate",
            user_email="api",
            resource_type="project",
            resource_id=source_path,
            details={"cloud_provider": cloud_provider},
        )
        try:
            config = VibeInfraConfig(
                source_path=source_path,
                project_name=project_name,
                cloud_provider=cloud_provider,
            )
            orchestrator = Orchestrator(
                source_path=config.source_path,
                project_name=config.project_name,
                cloud_provider=config.cloud_provider,
            )
            result = orchestrator.run()
            return {
                "success": result.success,
                "summary": result.summary,
                "files": {k: v[:500] + "..." if len(v) > 500 else v for k, v in result.output_files.items()},
                "cost": {
                    "monthly": result.context.cost_estimate.total_monthly_cost if result.context.cost_estimate else 0,
                    "yearly": result.context.cost_estimate.total_yearly_cost if result.context.cost_estimate else 0,
                } if result.context.cost_estimate else None,
                "errors": result.context.errors,
            }
        except Exception as e:
            audit.log("project.generate", user_email="api", success=False, error_message=str(e))
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/api/v1/layers")
    async def get_layers():
        """Get information about pipeline layers."""
        return {
            "layers": [
                {"id": 1, "name": "Repository Intelligence", "description": "Scan & detect frameworks, databases, services"},
                {"id": 2, "name": "Architecture Planner", "description": "Plan deployment strategy & service topology"},
                {"id": 3, "name": "Infrastructure Generator", "description": "Generate Dockerfile, Compose, Nginx, CI/CD, Terraform"},
                {"id": 4, "name": "Security Engine", "description": "SSL, secrets management, firewall, security checklist"},
                {"id": 5, "name": "Validation Sandbox", "description": "Validate generated infrastructure"},
                {"id": 6, "name": "Cloud Deployment Engine", "description": "AWS, GCP, Azure configurations"},
                {"id": 7, "name": "Cost Optimization", "description": "Cost estimation & recommendations"},
                {"id": 8, "name": "Knowledge Brain", "description": "Learn & enrich from best practices"},
            ]
        }

    # ── Teams ───────────────────────────────────────────────────

    @app.post("/api/v1/teams")
    async def create_team(name: str, description: str = ""):
        """Create a new team."""
        team = teams.create_team(name, description)
        audit.log("team.create", user_email="api", resource_type="team", resource_id=team.id)
        return team.model_dump()

    @app.get("/api/v1/teams")
    async def list_teams():
        """List all teams."""
        return [t.model_dump() for t in teams.list_teams()]

    # ── Audit ───────────────────────────────────────────────────

    @app.get("/api/v1/audit")
    async def get_audit_logs(limit: int = 100, user_id: str | None = None):
        """Get audit log entries."""
        entries = audit.get_entries(user_id=user_id, limit=limit)
        return [e.model_dump() for e in entries]

    @app.get("/api/v1/audit/stats")
    async def get_audit_stats():
        """Get audit log statistics."""
        return audit.get_stats()

    return app


def run_server(host: str = "0.0.0.0", port: int = 8000):
    """Run the API server."""
    import uvicorn
    app = create_api_app()
    uvicorn.run(app, host=host, port=port)
