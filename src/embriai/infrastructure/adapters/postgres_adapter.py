"""PostgreSQLAdapter — cloud StoragePort implementation for connected
facilities, districts, and the NPHCDA tier.

See SYSTEM_DESIGN.md D6 and D13. Implements the exact same StoragePort
interface as SQLiteAdapter (see that module's docstring) so
core/services/ code never needs to know which one it's talking to.

TODO(Phase 1-2): this adapter is a skeleton pending the choice of async
Postgres driver/ORM (asyncpg directly vs. SQLAlchemy 2.0 async vs.
encode/databases). Concept note does not specify an ORM, so this is
left open — flagged as an additional [ASSUMPTION] to resolve before
Phase 2 district dashboard work begins, since `contributing_factors`
needs to be stored as JSONB per SYSTEM_DESIGN.md section 6.2, which
affects the driver/ORM choice (asyncpg has native JSONB support;
SQLAlchemy needs the JSONB type imported from the postgres dialect).
"""

from __future__ import annotations

from uuid import UUID

from embriai.core.models.anc_visit import ANCVisit
from embriai.core.models.patient import Patient
from embriai.core.models.referral import Referral
from embriai.core.models.risk_result import RiskResult


class PostgreSQLAdapter:
    """Cloud StoragePort implementation. See module docstring — driver
    choice is not yet finalized; method bodies are TODO stubs that raise
    NotImplementedError rather than silently no-op, since silently
    failing a cloud write would be worse than a loud failure for a
    sync-critical adapter.
    """

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn
        # TODO(Phase 1-2): establish connection pool (e.g. asyncpg.create_pool)
        self._pool = None

    async def save_patient(self, patient: Patient) -> None:
        raise NotImplementedError("TODO(Phase 1-2): implement once driver/ORM is chosen.")

    async def get_patient(self, patient_id: UUID) -> Patient | None:
        raise NotImplementedError("TODO(Phase 1-2): implement once driver/ORM is chosen.")

    async def save_visit(self, visit: ANCVisit) -> None:
        raise NotImplementedError("TODO(Phase 1-2): implement once driver/ORM is chosen.")

    async def get_visit(self, visit_id: UUID) -> ANCVisit | None:
        raise NotImplementedError("TODO(Phase 1-2): implement once driver/ORM is chosen.")

    async def get_visits_for_patient(self, patient_id: UUID) -> list[ANCVisit]:
        raise NotImplementedError("TODO(Phase 1-2): implement once driver/ORM is chosen.")

    async def save_result(self, result: RiskResult) -> None:
        raise NotImplementedError("TODO(Phase 1-2): implement once driver/ORM is chosen.")

    async def get_result(self, result_id: UUID) -> RiskResult | None:
        raise NotImplementedError("TODO(Phase 1-2): implement once driver/ORM is chosen.")

    async def save_referral(self, referral: Referral) -> None:
        raise NotImplementedError("TODO(Phase 1-2): implement once driver/ORM is chosen.")

    async def get_unsynced_records(self) -> dict[str, list[UUID]]:
        # The cloud adapter has no concept of "unsynced" — it IS the
        # sync target. Returns empty per the StoragePort contract note.
        return {"visits": [], "results": [], "referrals": []}

    async def mark_synced(self, entity_type: str, entity_id: UUID) -> None:
        # No-op on the cloud side — synced_at is meaningful on the
        # SQLite (origin) side only.
        return None
