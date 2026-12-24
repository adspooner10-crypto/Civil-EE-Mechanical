"""Shared cross-discipline Pydantic models for Civil, EE, and Mechanical AI outputs."""

from __future__ import annotations

from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class DisciplineActionPlan(BaseModel):
    """Actionable engineering findings separated by discipline subtitle."""

    ee: list[str] = Field(default_factory=list, description="Electrical Engineering findings and actions")
    civil: list[str] = Field(default_factory=list, description="Civil / Structural / Geotechnical findings and actions")
    mechanical: list[str] = Field(default_factory=list, description="Mechanical / Rotating / HVAC / Hydraulics findings and actions")


class SolutionReport(BaseModel):
    """Standardized output contract returned by all five AI solution engines."""

    solution_id: str
    title: str
    facility: str
    risk_score: float = Field(..., ge=0.0, le=100.0)
    risk_level: RiskLevel
    metrics: dict[str, Any] = Field(default_factory=dict)
    anomalies: list[str] = Field(default_factory=list)
    disciplines: DisciplineActionPlan
    ai_summary: str
    llm_enriched: bool = False


def classify_risk(score: float) -> RiskLevel:
    if score >= 80.0:
        return RiskLevel.CRITICAL
    if score >= 55.0:
        return RiskLevel.HIGH
    if score >= 30.0:
        return RiskLevel.MODERATE
    return RiskLevel.LOW
