"""GET /api/v1/patients/{id}/visits. See SYSTEM_DESIGN.md section 7.1."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends

from embriai.api.dependencies import get_storage
from embriai.api.schemas.classification_schemas import ANCVisitCreateSchema
from embriai.core.ports.storage_port import StoragePort

router = APIRouter(prefix="/api/v1/patients", tags=["patients"])


@router.get("/{patient_id}/visits", response_model=list[ANCVisitCreateSchema])
async def get_patient_visits(
    patient_id: UUID,
    storage: StoragePort = Depends(get_storage),
) -> list[ANCVisitCreateSchema]:
    """Retrieve visit history for trend tracking (weight gain
    trajectory, multi-visit risk progression). See concept note
    "Programme Dashboard" section, "multi-visit trend tracking."
    """
    visits = await storage.get_visits_for_patient(patient_id)
    return [
        ANCVisitCreateSchema(
            patient_id=v.patient_id,
            facility_id=v.facility_id,
            visit_date=v.visit_date,
            systolic_bp=v.systolic_bp,
            diastolic_bp=v.diastolic_bp,
            haemoglobin=v.haemoglobin,
            obstetric_history=v.obstetric_history,
            gestational_age_weeks=v.gestational_age_weeks,
            weight_kg=v.weight_kg,
            presenting_symptoms=v.presenting_symptoms,
            equipment_available=v.equipment_available,
            recorded_by_device_id=v.recorded_by_device_id,
        )
        for v in visits
    ]
