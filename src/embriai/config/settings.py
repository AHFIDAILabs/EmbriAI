"""Application settings — Pydantic BaseSettings, env-driven.

See SYSTEM_DESIGN.md section 8 (Security Design, secrets management) and
.env.example for every variable documented.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- App ---
    app_name: str = "EmbriAI"
    app_env: str = Field(default="local", description="local | facility | district | nphcda")
    debug: bool = False

    # --- Database ---
    database_url: str | None = Field(
        default=None,
        description="PostgreSQL DSN. Required when app_env is not 'facility' "
        "(offline facility deployments use sqlite_db_path instead).",
    )
    sqlite_db_path: Path = Field(
        default=Path("./data/embriai_local.db"),
        description="Local SQLite file for offline facility deployment (D6).",
    )

    # --- Model artifacts ---
    xgboost_model_path: Path = Field(default=Path("./models/xgboost_latest.joblib"))
    ebm_model_path: Path = Field(default=Path("./models/ebm_latest.joblib"))
    active_classifier: str = Field(
        default="xgboost",
        description="xgboost | ebm — which model lineage is currently deployed (D10). "
        "Set by the clinical governance group at each validation milestone, "
        "not by engineering.",
    )

    # --- Auth (D11) ---
    device_credential_secret: str = Field(
        default="changeme-in-production",
        description="Used to hash/verify device credentials. MUST be overridden in any "
        "non-local environment.",
    )

    # --- DHIS2 (Phase 5) ---
    dhis2_base_url: str | None = None
    dhis2_username: str | None = None
    dhis2_password: str | None = None

    # --- MLflow (Phase 3+) ---
    mlflow_tracking_uri: str = Field(default="file:./mlruns")

    # --- Localisation (D9) ---
    default_locale: str = Field(default="en", description="en | ha | yo")

    # --- Clinical config paths ---
    clinical_rules_path: Path = Field(default=Path("./src/embriai/config/clinical_rules.yaml"))
    variable_weights_path: Path = Field(default=Path("./src/embriai/config/variable_weights.yaml"))


@lru_cache
def get_settings() -> Settings:
    """Cached settings accessor — see api/dependencies.py for FastAPI
    dependency-injection usage.
    """
    return Settings()
