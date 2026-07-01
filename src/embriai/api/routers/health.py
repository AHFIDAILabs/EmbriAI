"""GET /api/v1/health — liveness/readiness probe for Docker/orchestration
health checks. See SYSTEM_DESIGN.md section 7.1.
"""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api/v1", tags=["health"])

EMBRIAI_VERSION = "0.1.0-dev"


@router.get("/health")
async def health_check() -> dict:
    return {"status": "ok", "version": EMBRIAI_VERSION}
