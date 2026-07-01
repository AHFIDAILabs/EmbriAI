"""Structured JSON request logging with PII stripping. See
SYSTEM_DESIGN.md section 9 (Monitoring & Observability, log format).
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("embriai.requests")

# Fields that must never appear in a log line, even if present in a
# request/response body. See SYSTEM_DESIGN.md section 9: "patient-
# identifiable fields excluded from logs by construction."
#
# TODO(Phase 1): this list must be kept in sync with
# core/models/patient.py and core/models/anc_visit.py field names as
# those evolve — consider deriving this programmatically from the
# Pydantic models rather than maintaining a parallel hardcoded list,
# to avoid drift.
PII_FIELD_NAMES = frozenset(
    {
        "age",
        "gravidity",
        "parity",
        "known_comorbidities",
        "systolic_bp",
        "diastolic_bp",
        "haemoglobin",
        "obstetric_history",
        "presenting_symptoms",
        "weight_kg",
    }
)


class StructuredLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.monotonic()

        response = await call_next(request)

        duration_ms = (time.monotonic() - start) * 1000
        log_entry = {
            "timestamp": time.time(),
            "request_id": request_id,
            "event_type": "http_request",
            "level": "info",
            "payload": {
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round(duration_ms, 2),
                # facility_id is NOT PII (it's an operational identifier,
                # not patient data) — see PII_FIELD_NAMES above for what
                # IS excluded.
                "facility_id": request.headers.get("X-Facility-Id"),
            },
        }
        logger.info(json.dumps(log_entry))
        response.headers["X-Request-Id"] = request_id
        return response


def strip_pii(payload: dict) -> dict:
    """Recursively strips any key in PII_FIELD_NAMES from a dict before
    it is logged. Used by any call site that logs a request/response
    body directly (the middleware above only logs metadata, not bodies,
    by design — this helper exists for any future debug-logging path
    that might be tempted to log a full body).
    """
    if not isinstance(payload, dict):
        return payload
    return {
        k: (strip_pii(v) if isinstance(v, dict) else "[REDACTED]" if k in PII_FIELD_NAMES else v)
        for k, v in payload.items()
    }
