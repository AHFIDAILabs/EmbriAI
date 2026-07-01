"""GET /api/v1/dashboard/facility/{id}/summary and
/api/v1/dashboard/district/{lga}/summary. See SYSTEM_DESIGN.md section
7.1 and concept note "Programme Dashboard" (section 4.0).
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from embriai.api.schemas.dashboard_schemas import DistrictSummarySchema, FacilitySummarySchema

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


@router.get("/facility/{facility_id}/summary", response_model=FacilitySummarySchema)
async def get_facility_summary(facility_id: UUID) -> FacilitySummarySchema:
    """TODO(Phase 3): implement real aggregation query against
    StoragePort once a facility-level aggregation method exists.
    Concept note targets: facility-level risk distribution, referral
    tracking, geographic heat maps (heat map rendering itself lives in
    the Streamlit frontend, not this endpoint — this endpoint supplies
    the underlying data).
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail={
            "error_code": "NOT_IMPLEMENTED",
            "message": "Facility summary aggregation pending Phase 3.",
            "details": None,
        },
    )


@router.get("/district/{lga}/summary", response_model=DistrictSummarySchema)
async def get_district_summary(lga: str) -> DistrictSummarySchema:
    """TODO(Phase 3): implement cross-facility aggregation for a given
    LGA. Powers the district health officer dashboard per concept note
    section 4.0.
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail={
            "error_code": "NOT_IMPLEMENTED",
            "message": "District summary aggregation pending Phase 3.",
            "details": None,
        },
    )
