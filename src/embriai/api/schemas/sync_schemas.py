"""Schemas for POST /api/v1/sync/push. See SYSTEM_DESIGN.md section 7.1
and D6/D13 (offline-first sync)."""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel

from embriai.api.schemas.classification_schemas import ANCVisitCreateSchema, RiskResultSchema
from embriai.api.schemas.referral_schemas import ReferralSchema


class SyncBatchSchema(BaseModel):
    """Idempotent batch sync push from a facility device. See
    StoragePort.get_unsynced_records in core/ports/storage_port.py for
    the source-side query this batch is built from.
    """

    facility_id: UUID
    visits: list[ANCVisitCreateSchema] = []
    results: list[RiskResultSchema] = []
    referrals: list[ReferralSchema] = []


class SyncRecordStatus(BaseModel):
    record_id: UUID
    status: str  # "synced" | "conflict" | "error"
    detail: str | None = None


class SyncResultSchema(BaseModel):
    visits: list[SyncRecordStatus]
    results: list[SyncRecordStatus]
    referrals: list[SyncRecordStatus]
