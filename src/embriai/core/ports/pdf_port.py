"""PDFGenerationPort — interface for referral letter generation.

Implemented by infrastructure/adapters/reportlab_adapter.py. See
SYSTEM_DESIGN.md technology table row "PDF generation" and concept note
section 5.7.
"""

from __future__ import annotations

from typing import Protocol

from embriai.core.models.anc_visit import ANCVisit
from embriai.core.models.facility import Facility
from embriai.core.models.risk_result import RiskResult


class PDFGenerationPort(Protocol):
    def generate_referral_pdf(
        self,
        visit: ANCVisit,
        result: RiskResult,
        referring_facility: Facility,
        receiving_facility: Facility | None = None,
    ) -> bytes:
        """Generate a referral PDF containing patient risk tier,
        SHAP/EBM-flagged clinical variables, recommended action, and
        referring facility details (concept note section 5.7).

        Returns raw PDF bytes; the caller (referral_service.py) is
        responsible for persisting to storage and recording the path on
        the Referral entity.
        """
        ...
