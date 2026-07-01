"""POST /api/v1/sync/push. See SYSTEM_DESIGN.md section 7.1, D6, D13."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from embriai.api.schemas.sync_schemas import SyncBatchSchema, SyncResultSchema

router = APIRouter(prefix="/api/v1/sync", tags=["sync"])


@router.post("/push", response_model=SyncResultSchema)
async def push_sync_batch(payload: SyncBatchSchema) -> SyncResultSchema:
    """Facility-initiated sync push (offline -> cloud). Idempotent.

    TODO(Phase 2): implement against PostgreSQLAdapter once its driver/
    ORM choice is resolved (see infrastructure/adapters/postgres_adapter.py
    TODO). Conflict-resolution strategy is also an open TODO — see
    StoragePort.get_unsynced_records docstring in
    core/ports/storage_port.py: a RiskResult is immutable, so a sync
    conflict on a result should likely be flagged for clinical review
    rather than silently resolved last-write-wins.
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail={
            "error_code": "NOT_IMPLEMENTED",
            "message": "Sync push pending Phase 2 PostgreSQL adapter implementation.",
            "details": None,
        },
    )
