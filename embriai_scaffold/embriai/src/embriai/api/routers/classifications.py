"""POST/GET /api/v1/classifications. See SYSTEM_DESIGN.md section 7.1."""

from __future__ import annotations

from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status

from embriai.api.dependencies import get_risk_classifier_service, get_storage
from embriai.api.schemas.classification_schemas import ANCVisitCreateSchema, RiskResultSchema
from embriai.core.models.anc_visit import ANCVisit
from embriai.core.ports.storage_port import StoragePort
from embriai.core.services.risk_classifier import RiskClassifierService

router = APIRouter(prefix="/api/v1/classifications", tags=["classifications"])


@router.post("", response_model=RiskResultSchema, status_code=status.HTTP_200_OK)
async def create_classification(
    payload: ANCVisitCreateSchema,
    classifier_service: RiskClassifierService = Depends(get_risk_classifier_service),
    storage: StoragePort = Depends(get_storage),
) -> RiskResultSchema:
    """Submit an ANC visit and receive a risk classification.

    A `tier="withheld"` response (HTTP 200, not an error) means the UI
    must prompt for re-measurement rather than render a normal result —
    see SYSTEM_DESIGN.md section 7.1 and D5.

    TODO(Phase 1): `recorded_by_device_id` should be cross-checked
    against the authenticated DeviceIdentity (api/middleware/auth.py)
    once auth is wired in, rather than trusted from the request body
    as-is.
    """
    visit = ANCVisit(
        visit_id=uuid4(),
        patient_id=payload.patient_id,
        facility_id=payload.facility_id,
        visit_date=payload.visit_date or __import__("datetime").date.today(),
        systolic_bp=payload.systolic_bp,
        diastolic_bp=payload.diastolic_bp,
        haemoglobin=payload.haemoglobin,
        obstetric_history=payload.obstetric_history,
        gestational_age_weeks=payload.gestational_age_weeks,
        weight_kg=payload.weight_kg,
        presenting_symptoms=payload.presenting_symptoms,
        equipment_available=payload.equipment_available,
        recorded_by_device_id=payload.recorded_by_device_id,
    )
    await storage.save_visit(visit)

    result = classifier_service.classify(visit)
    await storage.save_result(result)

    return RiskResultSchema(**result.model_dump())


@router.get("/{result_id}", response_model=RiskResultSchema)
async def get_classification(
    result_id: UUID,
    storage: StoragePort = Depends(get_storage),
) -> RiskResultSchema:
    result = await storage.get_result(result_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error_code": "NOT_FOUND", "message": "Result not found.", "details": None},
        )
    return RiskResultSchema(**result.model_dump())
