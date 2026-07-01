"""Schemas for GET /api/v1/dashboard/*. See SYSTEM_DESIGN.md section 7.1
and concept note "Programme Dashboard" (section 4.0).
"""

from __future__ import annotations

from datetime import date
from uuid import UUID

from pydantic import BaseModel


class RiskDistribution(BaseModel):
    low: int
    moderate: int
    high: int
    withheld: int


class FacilitySummarySchema(BaseModel):
    facility_id: UUID
    facility_name: str
    period_start: date
    period_end: date
    risk_distribution: RiskDistribution
    referrals_generated: int
    referrals_acknowledged: int
    # TODO(Phase 3): data quality indicators (concept note: "facility-level
    # data quality indicators for district health officers") — exact
    # metric set pending clinical governance input. Candidate metrics:
    # withhold_rate, imputation_rate, equipment_unavailability_rate.
    data_quality_indicators: dict[str, float] = {}


class DistrictSummarySchema(BaseModel):
    lga: str
    period_start: date
    period_end: date
    facility_summaries: list[FacilitySummarySchema]
    aggregate_risk_distribution: RiskDistribution
