"""FastAPI application factory. Entrypoint: `uvicorn embriai.api.main:app`.

See SYSTEM_DESIGN.md section 11 (project structure) for why router
registration and middleware wiring live here, separate from
api/dependencies.py (DI wiring) and individual router modules (route
logic).
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from embriai.api.middleware.error_handling import register_error_handlers
from embriai.api.middleware.logging_middleware import StructuredLoggingMiddleware
from embriai.api.routers import classifications, dashboard, health, models, patients, referrals, sync
from embriai.config.settings import get_settings


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="EmbriAI",
        description="AI-powered maternal and neonatal risk stratification for "
        "antenatal care in Nigerian primary health facilities.",
        version="0.1.0-dev",
        debug=settings.debug,
    )

    # TODO(Phase 2): CORS origins should be locked down to known
    # Streamlit UI origins per deployment tier (facility/district/NPHCDA)
    # rather than left wide open — placeholder "*" below is acceptable
    # only for local Phase 1 development.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.app_env == "local" else [],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(StructuredLoggingMiddleware)

    register_error_handlers(app)

    app.include_router(health.router)
    app.include_router(classifications.router)
    app.include_router(referrals.router)
    app.include_router(patients.router)
    app.include_router(dashboard.router)
    app.include_router(sync.router)
    app.include_router(models.router)

    return app


app = create_app()
