"""Cost estimation models — the output of Layer 7 (Cost Optimization Engine)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ResourceCost(BaseModel):
    """Cost for a single resource."""

    resource_name: str
    resource_type: str = Field(description="compute | storage | network | database | cache | queue")
    provider: str = ""
    monthly_cost: float = 0.0
    unit: str = "USD/month"
    details: dict[str, Any] = Field(default_factory=dict)


class CostRecommendation(BaseModel):
    """A cost-saving recommendation."""

    title: str
    description: str
    potential_savings: float = 0.0
    unit: str = "USD/month"
    effort: str = "low"
    risk: str = "low"


class CostEstimate(BaseModel):
    """Complete cost estimate — Layer 7 result."""

    provider: str = ""
    resources: list[ResourceCost] = Field(default_factory=list)
    total_monthly_cost: float = 0.0
    total_yearly_cost: float = 0.0
    currency: str = "USD"
    recommendations: list[CostRecommendation] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)

    def compute_totals(self) -> None:
        self.total_monthly_cost = sum(r.monthly_cost for r in self.resources)
        self.total_yearly_cost = self.total_monthly_cost * 12

    class Config:
        extra = "allow"
