<div align="center">

# Vibe Infra Architect

### AI Infrastructure Architect + Deployment Copilot

**Give it a repo, get production-grade infrastructure.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-orange.svg)](https://docs.astral.sh/ruff/)
[![Tests: 14 passing](https://img.shields.io/badge/tests-14%20passing-brightgreen.svg)](./tests)

---

</div>

## What It Does

Vibe Infra Architect analyzes your source code and **automatically generates** everything you need to deploy it to production:

| Input | Output |
|-------|--------|
| Your Git repository | Dockerfiles, Docker Compose, Nginx configs |
| Framework detection | CI/CD pipelines (GitHub Actions) |
| Database detection | Terraform IaC, Ansible playbooks |
| Dependency analysis | Security configs (SSL, Vault, firewall) |
| | Cost estimates, deployment scripts |

No more wrestling with Docker, Nginx, SSL, or Terraform alone.

## Quick Start

```bash
# Install
pip install -e .

# Scan a repository
vibe-infra scan /path/to/project

# Generate full infrastructure
vibe-infra generate /path/to/project --cloud aws --output ./infra-output --write

# View pipeline layers
vibe-infra layers

# Start API server
vibe-infra serve --port 8000
```

## How It Works

The pipeline consists of **8 layers**, each producing validated output:

```
+--------------------------------------------------------------------+
|                    Vibe Infra Architect Pipeline                     |
+--------------------------------------------------------------------+
|                                                                      |
|  1.  Repository Intelligence  -->  Project Blueprint                 |
|      (JS, Python, Java, Go, Rust, Monorepo)                        |
|                                                                      |
|  2.  Architecture Planner     -->  Service Map + Strategy            |
|      (single VM, Docker Compose, Kubernetes)                         |
|                                                                      |
|  3.  Infrastructure Generator -->  Dockerfile, Compose, Nginx,      |
|      (CI/CD, Terraform, Ansible)     GitHub Actions, Terraform      |
|                                                                      |
|  4.  Security Engine          -->  SSL, Vault, Firewall,             |
|      (OWASP, container scanning)     Hardening scripts               |
|                                                                      |
|  5.  Validation Sandbox       -->  15+ configuration checks         |
|      (Docker, health, network)                                      |
|                                                                      |
|  6.  Cloud Deployment Engine  -->  AWS, GCP, Azure configs           |
|      (VPC, ECS, EKS, RDS, ALB)                                      |
|                                                                      |
|  7.  Cost Optimization        -->  Monthly/yearly cost estimate      |
|      (7+ optimization tips)                                         |
|                                                                      |
|  8.  Knowledge Brain           -->  7 curated knowledge bases        |
|      (versioned, searchable)                                        |
|                                                                      |
+--------------------------------------------------------------------+
```

## Supported Ecosystems

### Languages and Frameworks

| Language | Frameworks |
|----------|------------|
| JavaScript/TypeScript | Next.js, React, Vue, Nuxt, Express, NestJS, Fastify, Svelte, Gatsby |
| Python | Django, Flask, FastAPI, Celery, Scrapy, Click, Typer |
| Java | Spring Boot, Quarkus, Micronaut |
| Go | Gin, Echo, Fiber, Chi, Gorilla Mux |
| Rust | Actix-web, Rocket, Axum, Warp |

### Monorepo Support

Nx, Turborepo, Lerna, pnpm workspaces, yarn workspaces

### Cloud Providers

| Provider | Services |
|----------|----------|
| AWS | EC2, ECS Fargate, EKS, RDS, ALB, VPC, ECR, CloudWatch |
| GCP | Compute Engine, Cloud Run, GKE, Cloud SQL |
| Azure | VM, AKS, SQL Database, App Service |

### Infrastructure Generated

| Type | Files |
|------|-------|
| Container | Multi-stage Dockerfiles with health checks |
| Orchestration | docker-compose.yml with health checks, restart policies, dependency conditions |
| Reverse Proxy | Nginx with SSL termination, rate limiting, HSTS, WebSocket, Let's Encrypt |
| CI/CD | GitHub Actions pipeline (lint, test, build, deploy) |
| IaC | Terraform (VPC, ECS/EKS, RDS, ALB, IAM, CloudWatch) |
| Configuration | Ansible playbooks |
| Security | Vault config, AWS/GCP Secrets Manager, UFW firewall, hardening scripts |
| Cost | Detailed monthly/yearly breakdown with 7+ optimization recommendations |

## Example Output

```
$ vibe-infra generate ./my-project --cloud aws --write

+----------------------------------------+
|     Vibe Infra Architect Pipeline      |
+----------------------------------------+
| Source: ./my-project                   |
| Cloud: aws                              |
| Output: ./infra-output                  |
+----------------------------------------+

Pipeline Stages
+-----------------------------------+------------+
| Stage                             | Status     |
|-----------------------------------|------------|
| repository_intelligence           | Completed  |
| architecture_planning              | Completed  |
| infrastructure_generation         | Completed  |
| security_engine                   | Completed  |
| validation_sandbox                | Completed  |
| cloud_deployment                  | Completed  |
| cost_optimization                  | Completed  |
| knowledge_brain                   | Completed  |
+-----------------------------------+------------+

Generated Files (26 files)
+----------------------------------------+-------+
| File                                   | Lines |
|----------------------------------------+-------|
| Dockerfile.python                      | 18    |
| docker-compose.yml                     | 49    |
| nginx/nginx.conf                       | 45    |
| nginx/conf.d/app.conf                  | 32    |
| .github/workflows/ci-cd.yml           | 64    |
| terraform/main.tf                      | 134   |
| cloud/aws/main.tf                      | 244   |
| security/.env.template                | 6     |
| security/vault/vault.hcl              | 26    |
| security/harden.sh                    | 79    |
+----------------------------------------+-------+

Cost Estimate: $147.62/month | $1,771.44/year
Security: SSL enabled, 9 checklist items, 8 generated files
```

## Architecture

```
src/vibe_infra/
+-- cli.py                  # Click CLI (generate, scan, layers, serve)
+-- config.py                # VibeInfraConfig (Pydantic)
+-- output.py                # Output writer with manifest generation
|
+-- models/                  # 10 Pydantic data models
|   +-- project.py           #   ProjectBlueprint, FrameworkInfo, RuntimeInfo
|   +-- service.py            #   Service, ServiceMap, ServiceDependency
|   +-- architecture.py      #   ArchitecturePlan, DeploymentStrategy
|   +-- infrastructure.py     #   DockerfileSpec, DockerComposeSpec, NginxSpec
|   +-- security.py          #   SSLConfig, SecretsConfig, FirewallConfig
|   +-- validation.py        #   ValidationResult, ValidationCheck
|   +-- cloud.py              #   AWSDeployment, GCPDeployment, AzureDeployment
|   +-- cost.py                #   CostEstimate, ResourceCost
|   +-- pipeline.py            #   PipelineContext, PipelineResult
|
+-- scanner/                 # Layer 1: Repository Intelligence
|   +-- javascript.py        #   JS/TS framework detection (30+ frameworks)
|   +-- python.py             #   Python framework detection
|   +-- java.py               #   Java/Spring detection
|   +-- go.py                 #   Go module detection
|   +-- rust.py                #   Rust Cargo detection
|   +-- monorepo.py           #   Nx/Turborepo/Lerna/pnpm workspaces
|   +-- composer.py           #   Multi-scanner orchestration
|
+-- planner/                 # Layer 2: Architecture Planner
|   +-- service_map.py        #   Service topology builder
|   +-- network_topology.py   #   Network zone and link builder
|   +-- dependency_graph.py  #   Dependency graph with topological sort
|   +-- architecture_planner.py # Strategy selection
|
+-- generator/               # Layer 3: Infrastructure Generator
|   +-- dockerfile.py         #   Multi-stage Dockerfiles with health checks
|   +-- docker_compose.py     #   Compose with health checks and networks
|   +-- nginx.py              #   SSL termination, rate limiting, HSTS
|   +-- github_actions.py    #   CI/CD with matrix builds
|   +-- terraform.py          #   AWS VPC/ECS/EKS/RDS/ALB
|   +-- ansible.py            #   Ansible playbooks
|
+-- security/                # Layer 4: Security Engine
|   +-- ssl.py                #   Let's Encrypt SSL config
|   +-- secrets.py             #   .env.template generation
|   +-- firewall.py            #   UFW rules generation
|   +-- vault.py               #   HashiCorp Vault + AWS/GCP Secrets Manager
|   +-- container_scan.py     #   Dockerfile and Compose security scanning
|   +-- checklist.py           #   OWASP-aligned security checklist
|   +-- engine.py              #   Security orchestrator
|
+-- validator/               # Layer 5: Validation Sandbox
|   +-- docker_validator.py   #   Dockerfile and Compose validation
|   +-- health_check.py        #   Health check configuration validation
|   +-- network_validator.py  #   Network and SSL validation
|   +-- sandbox.py             #   Validation orchestrator
|
+-- cloud/                   # Layer 6: Cloud Deployment Engine
|   +-- aws.py                 #   AWS (VPC, ECS, EKS, RDS, ALB, IAM)
|   +-- gcp.py                 #   GCP (Compute, Cloud Run, GKE, Cloud SQL)
|   +-- azure.py               #   Azure (VM, AKS, SQL Database)
|
+-- cost/                    # Layer 7: Cost Optimization
|   +-- estimator.py           #   Real AWS/GCP/Azure pricing + 7 recommendations
|
+-- knowledge/               # Layer 8: Knowledge Brain
|   +-- store.py               #   Versioned JSON store with confidence scoring
|
+-- enterprise/              # Enterprise Features
|   +-- rbac.py                #   Role-Based Access Control (4 roles, 11 permissions)
|   +-- audit.py               #   Audit logging with persistence
|   +-- team.py                #   Team management
|   +-- models.py              #   User, Team, AuditLogEntry, APIKey
|
+-- api/                     # REST API
    +-- server.py              #   FastAPI server (analyze, generate, teams, audit)
|
+-- llm/                     # Future: LLM integration stub
    +-- base.py                #   BaseLLMProvider + NoopLLMProvider
```

## Security

This project takes security seriously. Every generated infrastructure includes:

- **SSL/TLS termination** with Let's Encrypt automation
- **HashiCorp Vault** for secrets management
- **AWS Secrets Manager / GCP Secret Manager** integration
- **Container security scanning** (Dockerfile and Compose pattern analysis)
- **UFW firewall rules** generation
- **Server hardening scripts** (SSH, fail2ban, auto-updates)
- **HSTS, CSP, X-Frame-Options** and other security headers
- **OWASP-aligned security checklist** (12+ items)

See [SECURITY.md](./SECURITY.md) for vulnerability reporting.

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](./CONTRIBUTING.md) for guidelines.

## License

This project is licensed under the MIT License. See [LICENSE](./LICENSE) for details.

---

<div align="center">

Built with dedication for developers who want production-grade infrastructure without the DevOps headache.

</div>
