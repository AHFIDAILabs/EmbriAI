"""ReferralService — orchestrates referral PDF generation and persistence.

See SYSTEM_DESIGN.md section 6.1 (Referral entity) and API endpoint
POST /api/v1/referrals in section 7.1.
"""

from __future__ import annotations

from embriai.core.models.anc_visit import ANCVisit
from embriai.core.models.facility import Facility
from embriai.core.models.referral import Referral
from embriai.core.models.risk_result import RiskResult
from embriai.core.ports.pdf_port import PDFGenerationPort
from embriai.core.ports.storage_port import StoragePort


class ReferralService:
    def __init__(self, pdf_port: PDFGenerationPort, storage: StoragePort) -> None:
        self._pdf_port = pdf_port
        self._storage = storage

    async def generate_referral(
        self,
        visit: ANCVisit,
        result: RiskResult,
        referring_facility: Facility,
        receiving_facility: Facility | None,
        storage_path_resolver: "callable[[bytes], str]",  # type: ignore[valid-type]
    ) -> Referral:
        """Generate and persist a referral PDF.

        `storage_path_resolver` is injected rather than hardcoded so this
        service doesn't need to know about the concrete file storage
        backend (local disk vs. cloud object storage) — see
        api/dependencies.py for how this is wired in Phase 1-2 (local
        disk) vs. Phase 5 (cloud storage at the NPHCDA tier, per D13).

        TODO(Phase 3): finalize whether storage_path_resolver should
        itself become a port (e.g. FileStoragePort) rather than an
        injected callable, once the Phase 5 cloud storage requirements
        are clearer.
        """
        pdf_bytes = self._pdf_port.generate_referral_pdf(
            visit=visit,
            result=result,
            referring_facility=referring_facility,
            receiving_facility=receiving_facility,
        )
        storage_path = storage_path_resolver(pdf_bytes)

        referral = Referral(
            visit_id=visit.visit_id,
            result_id=result.result_id,
            referring_facility_id=referring_facility.facility_id,
            receiving_facility_id=(
                receiving_facility.facility_id if receiving_facility else None
            ),
            pdf_storage_path=storage_path,
        )
        await self._storage.save_referral(referral)
        return referral
