"""Configuration management for the Vibe Infra Architect Agent."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class VibeInfraConfig(BaseModel):
    """Central configuration for the pipeline."""

    # Source
    source_path: str = "."
    project_name: str = ""

    # Cloud provider
    cloud_provider: str = "aws"

    # Output
    output_dir: str = "./infra-output"
    dry_run: bool = False

    # Pipeline stages to skip
    skip_stages: list[str] = Field(default_factory=list)

    # Scanner options
    detect_docker: bool = True
    detect_cicd: bool = True

    # Generator options
    generate_terraform: bool = True
    generate_ansible: bool = True
    generate_cicd: bool = True

    # Security options
    enable_ssl: bool = True
    enable_firewall: bool = True
    enable_rate_limiting: bool = True

    # Validation options
    skip_validation: bool = False

    # Cost estimation
    enable_cost_estimation: bool = True

    # Knowledge brain
    knowledge_store_path: str = "./data/knowledge.json"

    # LLM (future)
    llm_provider: str = "none"  # none, claude, gpt, etc.
    llm_api_key: str = ""
    llm_model: str = ""

    class Config:
        extra = "allow"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "VibeInfraConfig":
        """Create config from a dictionary."""
        return cls(**data)

    def get_output_path(self) -> Path:
        """Get the resolved output directory path."""
        return Path(self.output_dir).resolve()
