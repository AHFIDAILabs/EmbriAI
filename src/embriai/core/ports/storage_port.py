"""StoragePort — interface for persistence, implemented by both the
offline SQLite adapter and the cloud PostgreSQL adapter.

See SYSTEM_DESIGN.md D6 (offline-first storage) and section 6.2
(database schema notes). Both adapters implement the SAME interface so
`core/services/` code never branches on connectivity tier — the facility
device's dependency-injection wiring (api/dependencies.py) decides which
adapter to construct based on `Facility.connectivity_tier`.
"""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from embriai.core.models.anc_visit import ANCVisit
from embriai.core.models.patient import Patient
from embriai.core.models.referral import Referral
from embriai.core.models.risk_result import RiskResult


class StoragePort(Protocol):
    """All writes are synchronous from the caller's perspective on the
    facility-local adapter (SQLite); the PostgreSQL adapter's writes from
    a facility are expected to be invoked from a background sync worker,
    never inline on the classification request path. See
    SYSTEM_DESIGN.md section 4.3 (offline mode variance).
    """

    async def save_patient(self, patient: Patient) -> None: ...

    async def get_patient(self, patient_id: UUID) -> Patient | None: ...

    async def save_visit(self, visit: ANCVisit) -> None: ...

    async def get_visit(self, visit_id: UUID) -> ANCVisit | None: ...

    async def get_visits_for_patient(self, patient_id: UUID) -> list[ANCVisit]:
        """Used for weight_gain_trajectory derivation and multi-visit
        trend tracking on the programme dashboard.
        """
        ...

    async def save_result(self, result: RiskResult) -> None:
        """RiskResult is immutable once created (see SYSTEM_DESIGN.md
        section 8, audit logging) — there is intentionally no
        update_result method on this port.
        """
        ...

    async def get_result(self, result_id: UUID) -> RiskResult | None: ...

    async def save_referral(self, referral: Referral) -> None: ...

    async def get_unsynced_records(self) -> dict[str, list[UUID]]:
        """SQLite-adapter-only in practice (returns rows where
        synced_at IS NULL). Returns a dict keyed by entity type
        ('visits', 'results', 'referrals') mapping to lists of IDs
        pending sync. The PostgreSQL adapter may implement this as a
        no-op returning empty lists.

        TODO(Phase 2): finalize the conflict-resolution strategy for
        sync — currently last-write-wins is assumed but not yet decided
        by clinical governance (a sync conflict on a RiskResult should
        probably never silently overwrite, given immutability).
        """
        ...

    async def mark_synced(self, entity_type: str, entity_id: UUID) -> None: ...
