"""HMISSyncPort — interface for national health system integration.

Implemented by infrastructure/adapters/dhis2_adapter.py. See
SYSTEM_DESIGN.md technology table row "Health system integration" and
concept note section 5.7. Only aggregate, non-patient-identifiable data
crosses this boundary — see SYSTEM_DESIGN.md section 8 (Security Design).
"""

from __future__ import annotations

from datetime import date
from typing import Protocol
from uuid import UUID

from pydantic import BaseModel


class AggregateRiskReport(BaseModel):
    """Facility-level aggregate counts only — no patient identifiers.
    This is the only shape of data that HMISSyncPort implementations may
    transmit.
    """

    facility_id: UUID
    dhis2_org_unit_id: str
    report_period: date
    low_count: int
    moderate_count: int
    high_count: int
    withheld_count: int
    referrals_generated: int


class HMISSyncPort(Protocol):
    async def push_aggregate_report(self, report: AggregateRiskReport) -> bool:
        """Push an aggregate facility-period report to DHIS2.

        Returns True on success. Sync failures must be retried by the
        caller (see scripts/ and the sync worker design in
        SYSTEM_DESIGN.md section 4.3) — this method does not retry
        internally so failure handling stays observable at the call site.
        """
        ...

    async def get_org_unit_id(self, facility_id: UUID) -> str | None:
        """Resolve a facility's DHIS2 org unit ID, used during facility
        onboarding to populate Facility.dhis2_org_unit_id.
        """
        ...
