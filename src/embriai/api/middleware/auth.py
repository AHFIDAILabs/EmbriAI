"""Device-scoped bearer auth. See SYSTEM_DESIGN.md D11.

Phase 1-2: authenticates at the facility-device level using a long-lived
credential issued during onboarding, not per-health-worker login. See
D11 in SYSTEM_DESIGN.md for the explicit rationale and the trigger
condition for revisiting this before Phase 4.
"""

from __future__ import annotations

import hashlib
import hmac
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from embriai.config.settings import Settings, get_settings

bearer_scheme = HTTPBearer(auto_error=False)


class DeviceIdentity:
    """Resolved identity for an authenticated request. Attached to the
    request via FastAPI dependency injection — see
    api/routers/classifications.py for usage.
    """

    def __init__(self, facility_id: UUID, device_id: UUID) -> None:
        self.facility_id = facility_id
        self.device_id = device_id


def _hash_credential(raw_credential: str, secret: str) -> str:
    return hmac.new(secret.encode(), raw_credential.encode(), hashlib.sha256).hexdigest()


async def get_current_device(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> DeviceIdentity:
    """FastAPI dependency resolving the calling device's identity from
    its bearer token.

    TODO(Phase 1-2): replace the placeholder credential lookup below
    with a real lookup against the Facility.device_credential_hash field
    via StoragePort, once the facility onboarding flow
    (scripts/seed_facilities.py) exists. Currently raises 401
    unconditionally if no token is presented, and otherwise returns a
    placeholder identity to keep the API skeleton runnable end-to-end.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error_code": "MISSING_CREDENTIALS", "message": "Bearer token required."},
        )

    hashed = _hash_credential(credentials.credentials, settings.device_credential_secret)

    # TODO(Phase 1-2): look up `hashed` against stored
    # Facility.device_credential_hash via StoragePort.get_facility_by_credential_hash
    # (method to be added to StoragePort once facility onboarding is built).
    # Placeholder below allows the API skeleton to be exercised.
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail={
            "error_code": "AUTH_NOT_IMPLEMENTED",
            "message": "Device credential lookup pending Phase 1-2 facility onboarding flow.",
        },
    )
