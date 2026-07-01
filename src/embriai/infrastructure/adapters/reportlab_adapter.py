"""ReportLabAdapter — PDFGenerationPort implementation using ReportLab.

See SYSTEM_DESIGN.md technology table row "PDF generation" and concept
note section 5.7.
"""

from __future__ import annotations

from io import BytesIO

from embriai.core.models.anc_visit import ANCVisit
from embriai.core.models.facility import Facility
from embriai.core.models.risk_result import RiskResult

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.pdfgen import canvas
except ImportError:  # pragma: no cover
    canvas = None  # type: ignore[assignment]
    A4 = None  # type: ignore[assignment]
    cm = None  # type: ignore[assignment]


class ReportLabAdapter:
    """Generates referral PDFs containing patient risk tier,
    SHAP/EBM-flagged clinical variables, recommended action, and
    referring facility details.

    TODO(Phase 3): finalize the exact PDF layout with the clinical
    advisory group — this implementation produces a functionally
    complete but visually minimal document sufficient for the Phase 3
    deliverable; layout polish is explicitly deferred.
    """

    def generate_referral_pdf(
        self,
        visit: ANCVisit,
        result: RiskResult,
        referring_facility: Facility,
        receiving_facility: Facility | None = None,
    ) -> bytes:
        if canvas is None:
            raise ImportError(
                "reportlab must be installed to use ReportLabAdapter. "
                "Install with: pip install embriai[pdf]"
            )

        buffer = BytesIO()
        c = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        y = height - 2 * cm

        c.setFont("Helvetica-Bold", 16)
        c.drawString(2 * cm, y, "EmbriAI — Maternal Risk Referral")
        y -= 1.2 * cm

        c.setFont("Helvetica", 11)
        c.drawString(2 * cm, y, f"Referring facility: {referring_facility.name}")
        y -= 0.7 * cm
        if receiving_facility:
            c.drawString(2 * cm, y, f"Receiving facility: {receiving_facility.name}")
            y -= 0.7 * cm
        c.drawString(2 * cm, y, f"Visit date: {visit.visit_date.isoformat()}")
        y -= 1.0 * cm

        c.setFont("Helvetica-Bold", 13)
        c.drawString(2 * cm, y, f"Risk tier: {result.tier.value.upper()}")
        y -= 0.8 * cm

        c.setFont("Helvetica", 11)
        if result.rules_triggered:
            c.drawString(2 * cm, y, "Triggered rules:")
            y -= 0.6 * cm
            for rule in result.rules_triggered:
                c.drawString(2.5 * cm, y, f"- {rule}")
                y -= 0.5 * cm

        if result.contributing_factors:
            c.drawString(2 * cm, y, "Contributing factors:")
            y -= 0.6 * cm
            for factor in result.contributing_factors:
                c.drawString(
                    2.5 * cm,
                    y,
                    f"- {factor.variable_name} ({factor.direction.value}): "
                    f"{factor.contribution_value:.3f}",
                )
                y -= 0.5 * cm

        y -= 0.5 * cm
        c.setFont("Helvetica-Bold", 11)
        c.drawString(2 * cm, y, "Recommended action:")
        y -= 0.6 * cm
        c.setFont("Helvetica", 11)
        c.drawString(2 * cm, y, result.recommended_action)

        c.showPage()
        c.save()
        return buffer.getvalue()
