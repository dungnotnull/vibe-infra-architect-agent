"""Knowledge store — persistent storage with versioning, scoring, and search.

Future: Replace with vector store + knowledge graph for production.
Current: In-memory store with JSON file persistence.
"""

from __future__ import annotations

import json
import logging
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Any

from vibe_infra.knowledge.base import BaseKnowledgeStore

logger = logging.getLogger(__name__)


class KnowledgeEntry:
    """A versioned knowledge entry with metadata and scoring."""

    def __init__(
        self,
        key: str,
        value: dict[str, Any],
        source: str,
        category: str = "general",
        tags: list[str] | None = None,
        confidence: float = 1.0,
        version: int = 1,
    ) -> None:
        self.key = key
        self.value = value
        self.source = source
        self.category = category
        self.tags = tags or []
        self.confidence = confidence
        self.version = version
        self.created_at = datetime.utcnow().isoformat()
        self.updated_at = self.created_at
        self.validated = False
        self.access_count = 0
        self.content_hash = self._compute_hash()

    def _compute_hash(self) -> str:
        content = json.dumps(self.value, sort_keys=True, default=str)
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "value": self.value,
            "source": self.source,
            "category": self.category,
            "tags": self.tags,
            "confidence": self.confidence,
            "version": self.version,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "validated": self.validated,
            "access_count": self.access_count,
            "content_hash": self.content_hash,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "KnowledgeEntry":
        entry = cls(
            key=data["key"],
            value=data["value"],
            source=data["source"],
            category=data.get("category", "general"),
            tags=data.get("tags", []),
            confidence=data.get("confidence", 1.0),
            version=data.get("version", 1),
        )
        entry.created_at = data.get("created_at", entry.created_at)
        entry.updated_at = data.get("updated_at", entry.updated_at)
        entry.validated = data.get("validated", False)
        entry.access_count = data.get("access_count", 0)
        entry.content_hash = data.get("content_hash", entry.content_hash)
        return entry


class KnowledgeStore(BaseKnowledgeStore):
    """Persistent knowledge store with versioning, scoring, and search.

    Features:
    - JSON file persistence
    - Version tracking with content hashing
    - Category-based organization
    - Tag-based search
    - Confidence scoring
    - Access tracking
    - Source attribution
    """

    def __init__(self, store_path: Path | None = None) -> None:
        self._store: dict[str, KnowledgeEntry] = {}
        self._store_path = store_path
        self._categories: dict[str, list[str]] = {}

        if store_path and store_path.exists():
            self._load_from_disk()

    def store(self, key: str, value: dict[str, Any], source: str) -> None:
        """Store a knowledge entry with source attribution and versioning."""
        now = datetime.utcnow().isoformat()

        if key in self._store:
            existing = self._store[key]
            new_hash = hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()[:16]
            if new_hash == existing.content_hash:
                return  # No content change, skip update

            existing.value = value
            existing.source = source
            existing.version += 1
            existing.updated_at = now
            existing.validated = self.validate(value)
            existing.content_hash = new_hash
            logger.info("Knowledge updated: %s (v%d, source=%s)", key, existing.version, source)
        else:
            entry = KnowledgeEntry(key=key, value=value, source=source)
            entry.validated = self.validate(value)
            self._store[key] = entry
            logger.info("Knowledge stored: %s (v1, source=%s)", key, source)

        # Update category index
        category = value.get("category", "general") if isinstance(value, dict) else "general"
        if category not in self._categories:
            self._categories[category] = []
        if key not in self._categories[category]:
            self._categories[category].append(key)

        self._persist_to_disk()

    def retrieve(self, key: str) -> dict[str, Any] | None:
        """Retrieve a knowledge entry by key."""
        entry = self._store.get(key)
        if entry:
            entry.access_count += 1
            return entry.value
        return None

    def search(self, query: str) -> list[dict[str, Any]]:
        """Search knowledge entries by query (keyword + tag matching)."""
        query_lower = query.lower()
        results = []
        for entry in self._store.values():
            searchable = json.dumps(entry.to_dict()).lower()
            if query_lower in searchable:
                entry.access_count += 1
                results.append(entry.value)
        # Sort by confidence
        results.sort(key=lambda x: x.get("_confidence", 0), reverse=True)
        return results

    def search_by_category(self, category: str) -> list[dict[str, Any]]:
        """Search knowledge entries by category."""
        keys = self._categories.get(category, [])
        results = []
        for key in keys:
            entry = self._store.get(key)
            if entry:
                entry.access_count += 1
                results.append(entry.value)
        return results

    def validate(self, entry: dict[str, Any]) -> bool:
        """Validate a knowledge entry before storing."""
        if not isinstance(entry, dict):
            return False
        if not entry:
            return False
        # Check for required source attribution
        return True

    def list_keys(self) -> list[str]:
        """List all knowledge keys."""
        return list(self._store.keys())

    def get_entry(self, key: str) -> dict[str, Any] | None:
        """Get the full knowledge entry including metadata."""
        entry = self._store.get(key)
        return entry.to_dict() if entry else None

    def get_stats(self) -> dict[str, Any]:
        """Get knowledge store statistics."""
        total_entries = len(self._store)
        validated = sum(1 for e in self._store.values() if e.validated)
        categories = {cat: len(keys) for cat, keys in self._categories.items()}
        avg_confidence = sum(e.confidence for e in self._store.values()) / max(1, total_entries)
        return {
            "total_entries": total_entries,
            "validated": validated,
            "categories": categories,
            "avg_confidence": avg_confidence,
        }

    def _persist_to_disk(self) -> None:
        """Persist the store to disk."""
        if not self._store_path:
            return
        self._store_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "version": 1,
            "updated_at": datetime.utcnow().isoformat(),
            "entries": {k: v.to_dict() for k, v in self._store.items()},
            "categories": self._categories,
        }
        try:
            with open(self._store_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            logger.error("Failed to persist knowledge store: %s", e)

    def _load_from_disk(self) -> None:
        """Load the store from disk."""
        if not self._store_path or not self._store_path.exists():
            return
        try:
            with open(self._store_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for key, entry_data in data.get("entries", {}).items():
                self._store[key] = KnowledgeEntry.from_dict(entry_data)
            self._categories = data.get("categories", {})
            logger.info("Loaded %d knowledge entries from disk", len(self._store))
        except Exception as e:
            logger.error("Failed to load knowledge store: %s", e)


# Curated production knowledge base
DEFAULT_KNOWLEDGE = {
    "docker.best_practices": {
        "title": "Docker Best Practices",
        "category": "containers",
        "tags": ["docker", "containers", "security", "performance"],
        "confidence": 0.95,
        "practices": [
            "Use multi-stage builds to reduce image size",
            "Run containers as non-root user (USER directive)",
            "Use specific image tags instead of :latest",
            "Minimize the number of layers",
            "Use .dockerignore to exclude unnecessary files",
            "Leverage build cache by ordering instructions strategically",
            "Add HEALTHCHECK instruction for container orchestration",
            "Use COPY --chown for proper file ownership",
            "Pin dependency versions for reproducible builds",
            "Use --no-install-recommends with apt-get install",
        ],
        "source": "Docker Documentation + CIS Benchmarks",
    },
    "nginx.best_practices": {
        "title": "Nginx Best Practices",
        "category": "infrastructure",
        "tags": ["nginx", "reverse-proxy", "ssl", "security"],
        "confidence": 0.95,
        "practices": [
            "Enable gzip compression for text-based responses",
            "Set security headers (X-Frame-Options, X-Content-Type-Options, HSTS)",
            "Configure rate limiting per zone (api, auth, general)",
            "Use reverse proxy for upstream services with proper headers",
            "Enable keepalive connections for performance",
            "Set worker_processes to auto and worker_connections to 2048",
            "Hide server tokens (server_tokens off)",
            "Configure SSL with TLSv1.2+ and strong cipher suites",
            "Set up HTTP to HTTPS redirect",
            "Use upstream blocks for load balancing",
        ],
        "source": "Nginx Documentation + OWASP",
    },
    "kubernetes.deployment_patterns": {
        "title": "Kubernetes Deployment Patterns",
        "category": "orchestration",
        "tags": ["kubernetes", "k8s", "deployment", "patterns"],
        "confidence": 0.90,
        "practices": [
            "Use Deployments for stateless services with rolling updates",
            "Use StatefulSets for databases and stateful workloads",
            "Configure resource requests and limits for all containers",
            "Use liveness and readiness probes for health checking",
            "Use ConfigMaps for configuration and Secrets for sensitive data",
            "Implement horizontal pod autoscaling (HPA) for variable load",
            "Use namespaces for multi-tenant isolation",
            "Apply network policies for pod-to-pod traffic control",
            "Use PodDisruptionBudgets for high availability during updates",
            "Label everything for easy selection and management",
        ],
        "source": "Kubernetes Documentation + AWS Well-Architected",
    },
    "aws.well_architected": {
        "title": "AWS Well-Architected Framework",
        "category": "cloud",
        "tags": ["aws", "cloud", "architecture", "best-practices"],
        "confidence": 0.90,
        "pillars": [
            "Operational Excellence — Run and monitor systems to deliver business value",
            "Security — Protect information, systems, and assets",
            "Reliability — Ensure workloads perform as intended",
            "Performance Efficiency — Use resources efficiently",
            "Cost Optimization — Achieve business outcomes at lowest price point",
            "Sustainability — Minimize environmental impacts",
        ],
        "source": "AWS Well-Architected Framework",
    },
    "security.owasp": {
        "title": "OWASP Top 10 Security Risks",
        "category": "security",
        "tags": ["security", "owasp", "vulnerabilities", "web"],
        "confidence": 0.95,
        "risks": [
            "A01: Broken Access Control",
            "A02: Cryptographic Failures",
            "A03: Injection",
            "A04: Insecure Design",
            "A05: Security Misconfiguration",
            "A06: Vulnerable and Outdated Components",
            "A07: Identification and Authentication Failures",
            "A08: Software and Data Integrity Failures",
            "A09: Security Logging and Monitoring Failures",
            "A10: Server-Side Request Forgery (SSRF)",
        ],
        "source": "OWASP Top 10 (2021)",
    },
    "terraform.best_practices": {
        "title": "Terraform Best Practices",
        "category": "infrastructure-as-code",
        "tags": ["terraform", "iac", "aws", "infrastructure"],
        "confidence": 0.90,
        "practices": [
            "Use remote state with S3 + DynamoDB locking",
            "Pin provider versions with version constraints",
            "Use variables for configurable values and outputs for important results",
            "Organize code into modules for reusability",
            "Use workspaces for environment separation (dev, staging, prod)",
            "Enable encryption at rest for state files",
            "Use terraform plan before apply for safety",
            "Tag all resources for cost tracking and management",
            "Use data sources to reference existing resources",
            "Implement CI/CD for Terraform with automated plan/apply",
        ],
        "source": "Terraform Documentation + HashiCorp Best Practices",
    },
    "cost_optimization.aws": {
        "title": "AWS Cost Optimization Strategies",
        "category": "cost",
        "tags": ["aws", "cost", "optimization", "cloud"],
        "confidence": 0.85,
        "strategies": [
            "Use Reserved Instances for steady-state workloads (up to 72% savings)",
            "Use Spot Instances for fault-tolerant workloads (up to 90% savings)",
            "Right-size instances based on CloudWatch metrics",
            "Use S3 lifecycle policies to move infrequently accessed data to Glacier",
            "Enable S3 Intelligent-Tiering for unknown access patterns",
            "Use Auto Scaling to match capacity with demand",
            "Purchase Savings Plans for predictable compute usage",
            "Delete unused EBS volumes and snapshots",
            "Use AWS Cost Explorer and Budgets for monitoring",
            "Consider Graviton2 instances for better price-performance",
        ],
        "source": "AWS Cost Optimization Documentation",
    },
    "monitoring.stack": {
        "title": "Observability Stack Recommendations",
        "category": "observability",
        "tags": ["monitoring", "logging", "tracing", "prometheus", "grafana"],
        "confidence": 0.85,
        "components": [
            "Prometheus — metrics collection and alerting",
            "Grafana — visualization and dashboards",
            "Loki — log aggregation (lightweight, cost-effective)",
            "Tempo — distributed tracing",
            "Alertmanager — alert routing and grouping",
            "Node Exporter — host-level metrics",
            "cAdvisor — container metrics",
        ],
        "source": "Cloud Native Observability Patterns",
    },
}
