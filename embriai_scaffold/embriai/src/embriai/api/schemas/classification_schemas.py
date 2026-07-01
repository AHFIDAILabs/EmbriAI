"""Schemas for POST/GET /api/v1/classifications. See SYSTEM_DESIGN.md
section 7.1.
"""

from __future__ import annotations

from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field

from embriai.core.models.anc_visit import EquipmentAvailability
from embriai.core.models.risk_result import ContributingFactor, RiskSource, RiskTier


class ANCVisitCreateSchema(BaseModel):
    """Request body for POST /api/v1/classifications."""

    patient_id: UUID
    facility_id: UUID
    visit_date: date | None = None
    systolic_bp: float | None = Field(default=None, ge=40, le=300)
    diastolic_bp: float | None = Field(default=None, ge=20, le=200)
    haemoglobin: float | None = Field(default=None, ge=2.0, le=20.0)
    obstetric_history: list[str] = Field(default_factory=list)
    gestational_age_weeks: float | None = Field(default=None, ge=4, le=44)
    weight_kg: float | None = Field(default=None, ge=25, le=200)
    presenting_symptoms: list[str] = Field(default_factory=list)
    equipment_available: EquipmentAvailability = Field(default_factory=EquipmentAvailability)
    recorded_by_device_id: UUID


class RiskResultSchema(BaseModel):
    """Response body for POST/GET /api/v1/classifications."""

    result_id: UUID
    visit_id: UUID
    tier: RiskTier
    confidence: float | None
    source: RiskSource
    rules_triggered: list[str]
    contributing_factors: list[ContributingFactor]
    recommended_action: str
    model_version: str | None
