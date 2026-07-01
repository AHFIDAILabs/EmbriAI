"""DHIS2Adapter — HMISSyncPort implementation for DHIS2 Web API
integration.

See SYSTEM_DESIGN.md technology table row "Health system integration"
and concept note section 5.7. Only AggregateRiskReport (facility-level
counts, no patient identifiers) is ever transmitted — see
SYSTEM_DESIGN.md section 8 (Security Design).
"""

from __future__ import annotations

from uuid import UUID

from embriai.core.ports.hmis_sync_port import AggregateRiskReport

try:
    import httpx
except ImportError:  # pragma: no cover
    httpx = None  # type: ignore[assignment]


class DHIS2Adapter:
    """TODO(Phase 5): this adapter is a skeleton. Real implementation
    requires DHIS2 instance credentials and the specific data set /
    data element IDs configured on the NPHCDA DHIS2 instance, which are
    not available until Phase 5 onboarding with NPHCDA. See
    SYSTEM_DESIGN.md roadmap table, Phase 5 row.
    """

    def __init__(self, base_url: str, username: str, password: str) -> None:
        self._base_url = base_url.rstrip("/")
        self._username = username
        self._password = password
        if httpx is None:
            raise ImportError(
                "httpx must be installed to use DHIS2Adapter. "
                "Install with: pip install embriai[integrations]"
            )
        self._client = httpx.AsyncClient(
            base_url=self._base_url, auth=(username, password)
        )

    async def push_aggregate_report(self, report: AggregateRiskReport) -> bool:
        """TODO(Phase 5): map AggregateRiskReport fields to DHIS2
        dataValueSets payload shape, using the actual data element IDs
        provisioned on the NPHCDA DHIS2 instance. Current implementation
        is a stub that demonstrates the call shape only.
        """
        payload = {
            "dataSet": "TODO_DATASET_ID",
            "completeDate": report.report_period.isoformat(),
            "orgUnit": report.dhis2_org_unit_id,
            "dataValues": [
                {"dataElement": "TODO_LOW_COUNT_ID", "value": str(report.low_count)},
                {"dataElement": "TODO_MODERATE_COUNT_ID", "value": str(report.moderate_count)},
                {"dataElement": "TODO_HIGH_COUNT_ID", "value": str(report.high_count)},
                {"dataElement": "TODO_WITHHELD_COUNT_ID", "value": str(report.withheld_count)},
                {
                    "dataElement": "TODO_REFERRALS_COUNT_ID",
                    "value": str(report.referrals_generated),
                },
            ],
        }
        try:
            response = await self._client.post("/api/dataValueSets", json=payload)
            return response.status_code in (200, 201)
        except Exception:  # noqa: BLE001
            # TODO(Phase 5): proper error classification and retry policy.
            return False

    async def get_org_unit_id(self, facility_id: UUID) -> str | None:
        """TODO(Phase 5): query DHIS2 organisationUnits endpoint by
        facility metadata match (likely by name + LGA) during facility
        onboarding. Stub returns None.
        """
        return None
