"""GET /api/v1/models/active. See SYSTEM_DESIGN.md section 7.1."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from embriai.config.settings import Settings, get_settings

router = APIRouter(prefix="/api/v1/models", tags=["models"])


@router.get("/active")
async def get_active_model(settings: Settings = Depends(get_settings)) -> dict:
    """Returns metadata on the currently active model version for a
    given facility connectivity tier — used by the offline client to
    check if a local model update is needed.

    TODO(Phase 3): implement against ModelRegistryPort
    (infrastructure/adapters/mlflow_adapter.py) once models are
    registered in MLflow. Currently returns the static config value.
    """
    return {
        "active_classifier": settings.active_classifier,
        "version": "dev-placeholder",
        "note": "TODO(Phase 3): wire to ModelRegistryPort.get_active_version()",
    }
