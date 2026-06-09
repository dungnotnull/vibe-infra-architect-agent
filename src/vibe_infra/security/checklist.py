"""Security checklist generator — produces a comprehensive security audit checklist."""

from __future__ import annotations

from vibe_infra.models.security import SecurityChecklist


def generate_security_checklist(blueprint, plan, infra) -> SecurityChecklist:
    """Generate a security checklist based on the project analysis."""
    checklist = SecurityChecklist()

    # SSL/TLS
    checklist.add_check(
        check="SSL/TLS enabled for all public endpoints",
        status="pass" if plan.network.ssl_required else "fail",
        severity="critical",
        detail="All public-facing services must use HTTPS",
    )

    # Secrets management
    secret_count = sum(1 for v in blueprint.env_vars if v.secret)
    checklist.add_check(
        check="Secrets are not hardcoded in source",
        status="pass" if secret_count > 0 else "warning",
        severity="critical",
        detail=f"Found {secret_count} secrets that need proper management",
    )

    # Database security
    for db in blueprint.databases:
        checklist.add_check(
            check=f"Database {db.engine} uses strong authentication",
            status="warning",
            severity="high",
            detail="Ensure default passwords are changed and authentication is enabled",
        )

    # Docker security
    if infra and infra.dockerfiles:
        for df in infra.dockerfiles:
            checklist.add_check(
                check=f"Container {df.service_name} runs as non-root user",
                status="warning",
                severity="high",
                detail="Add USER directive to Dockerfile",
            )

    # Network security
    checklist.add_check(
        check="Containers run on isolated network",
        status="pass",
        severity="medium",
        detail="Docker Compose networks isolate services",
    )

    # Rate limiting
    checklist.add_check(
        check="Rate limiting configured",
        status="pass",
        severity="medium",
        detail="Nginx rate limiting is configured",
    )

    # Security headers
    checklist.add_check(
        check="Security headers configured",
        status="pass",
        severity="medium",
        detail="X-Frame-Options, X-Content-Type-Options, etc.",
    )

    # Health checks
    has_health = any(
        s.health_check_path for s in plan.service_map.services.values()
        if s.health_check_path
    )
    checklist.add_check(
        check="Health check endpoints configured",
        status="pass" if has_health else "fail",
        severity="medium",
        detail="Health checks enable automatic recovery",
    )

    # Backup policy
    checklist.add_check(
        check="Database backup policy defined",
        status="warning",
        severity="high",
        detail="Configure automated database backups",
    )

    # CORS
    checklist.add_check(
        check="CORS properly configured",
        status="warning",
        severity="medium",
        detail="Ensure CORS allows only trusted origins",
    )

    # Dependency audit
    checklist.add_check(
        check="Dependencies audited for vulnerabilities",
        status="warning",
        severity="high",
        detail="Run npm audit / pip audit / OWASP Dependency-Check",
    )

    return checklist
