"""POST /api/v1/referrals. See SYSTEM_DESIGN.md section 7.1."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status

from embriai.api.dependencies import get_storage
from embriai.api.schemas.referral_schemas import ReferralCreateSchema, ReferralSchema
from embriai.core.ports.storage_port import StoragePort
from embriai.core.services.referral_service import ReferralService
from embriai.infrastructure.adapters.reportlab_adapter import ReportLabAdapter

router = APIRouter(prefix="/api/v1/referrals", tags=["referrals"])

# TODO(Phase 3): replace this local-disk path resolver with a real
# FileStoragePort once Phase 5 cloud storage requirements are clear —
# see the TODO in core/services/referral_service.py.
_LOCAL_REFERRAL_STORAGE_DIR = Path("./data/referrals")


def _local_storage_path_resolver(pdf_bytes: bytes) -> str:
    _LOCAL_REFERRAL_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    path = _LOCAL_REFERRAL_STORAGE_DIR / f"{uuid4()}.pdf"
    path.write_bytes(pdf_bytes)
    return str(path)


def get_referral_service(storage: StoragePort = Depends(get_storage)) -> ReferralService:
    return ReferralService(pdf_port=ReportLabAdapter(), storage=storage)


@router.post("", response_model=ReferralSchema, status_code=status.HTTP_201_CREATED)
async def create_referral(
    payload: ReferralCreateSchema,
    storage: StoragePort = Depends(get_storage),
    referral_service: ReferralService = Depends(get_referral_service),
) -> ReferralSchema:
    """Generate a referral PDF for a given visit/result.

    TODO(Phase 1): facility/patient lookups below are placeholders —
    real implementation needs Facility records resolvable via
    StoragePort (StoragePort currently has no get_facility method; add
    one alongside facility onboarding work, see api/middleware/auth.py
    TODO for the related dependency).
    """
    visit = await storage.get_visit(payload.visit_id)
    if visit is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error_code": "NOT_FOUND", "message": "Visit not found.", "details": None},
        )
    result = await storage.get_result(payload.result_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error_code": "NOT_FOUND", "message": "Result not found.", "details": None},
        )

    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail={
            "error_code": "FACILITY_LOOKUP_NOT_IMPLEMENTED",
            "message": "Referral generation pending Facility storage lookup (Phase 1 TODO).",
            "details": None,
        },
    )
