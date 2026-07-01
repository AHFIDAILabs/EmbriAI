"""Schemas for POST /api/v1/referrals. See SYSTEM_DESIGN.md section 7.1."""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel

from embriai.core.models.referral import ReferralStatus


class ReferralCreateSchema(BaseModel):
    visit_id: UUID
    result_id: UUID
    receiving_facility_id: UUID | None = None


class ReferralSchema(BaseModel):
    referral_id: UUID
    visit_id: UUID
    result_id: UUID
    referring_facility_id: UUID
    receiving_facility_id: UUID | None
    pdf_storage_path: str
    status: ReferralStatus
    outcome: str | None
