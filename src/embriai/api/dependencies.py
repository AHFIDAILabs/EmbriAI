"""FastAPI dependency-injection wiring. This is the ONLY place that
constructs concrete adapters and binds them to core/ports/ interfaces
for use by routers. See SYSTEM_DESIGN.md section 11 (project structure)
and section 4 (architecture) for why this boundary matters: routers
depend on core/services/, never directly on infrastructure/adapters/.
"""

from __future__ import annotations

from functools import lru_cache

import yaml
from fastapi import Depends

from embriai.config.settings import Settings, get_settings
from embriai.core.ports.classifier_port import ClassifierPort
from embriai.core.ports.storage_port import StoragePort
from embriai.core.services.explainability import ExplainabilityService
from embriai.core.services.preprocessing import PreprocessingService
from embriai.core.services.risk_classifier import RiskClassifierService
from embriai.core.services.rule_engine import RuleEngineService
from embriai.infrastructure.adapters.sqlite_adapter import SQLiteAdapter


@lru_cache
def get_clinical_rules(settings: Settings = Depends(get_settings)) -> dict:  # type: ignore[misc]
    """Loads config/clinical_rules.yaml. Cached since this is reviewed/
    versioned config, not request-scoped data — see SYSTEM_DESIGN.md D2
    and config/clinical_rules.yaml's change-control header.

    NOTE: lru_cache + a Depends() default argument together are a known
    FastAPI anti-pattern for anything that needs to vary by settings
    instance across tests. TODO(Phase 1): replace with FastAPI's
    `Depends` + `app.dependency_overrides` pattern in tests rather than
    relying on lru_cache busting; flagged here rather than silently
    left as a footgun.
    """
    with open(settings.clinical_rules_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_rule_engine(rules: dict = Depends(get_clinical_rules)) -> RuleEngineService:
    return RuleEngineService(rule_config=rules)


def get_preprocessing_service() -> PreprocessingService:
    return PreprocessingService()


def get_classifier(settings: Settings = Depends(get_settings)) -> ClassifierPort:
    """Returns the currently active classifier per
    settings.active_classifier (D10 — clinical governance group decides
    via config, not code branch).

    TODO(Phase 1): once XGBoostAdapter.from_artifact() is exercised
    against a real trained model (scripts/train_xgboost.py output), wire
    that here. Currently imports lazily to avoid a hard dependency on
    xgboost/shap being installed just to import this module.
    """
    if settings.active_classifier == "xgboost":
        from embriai.infrastructure.adapters.xgboost_adapter import XGBoostAdapter

        return XGBoostAdapter.from_artifact(
            settings.xgboost_model_path, version="dev-placeholder"
        )
    elif settings.active_classifier == "ebm":
        from embriai.infrastructure.adapters.ebm_adapter import EBMAdapter

        return EBMAdapter.from_artifact(settings.ebm_model_path, version="dev-placeholder")
    raise ValueError(f"Unknown active_classifier: {settings.active_classifier}")


def get_explainability_service(
    classifier: ClassifierPort = Depends(get_classifier),
) -> ExplainabilityService:
    # Both XGBoostAdapter and EBMAdapter implement ExplainabilityPort
    # themselves (see SYSTEM_DESIGN.md D3 module docstrings in those
    # adapters), so the same object satisfies both ports here.
    return ExplainabilityService(explainability_port=classifier)  # type: ignore[arg-type]


def get_risk_classifier_service(
    rule_engine: RuleEngineService = Depends(get_rule_engine),
    preprocessing: PreprocessingService = Depends(get_preprocessing_service),
    classifier: ClassifierPort = Depends(get_classifier),
    explainability: ExplainabilityService = Depends(get_explainability_service),
) -> RiskClassifierService:
    return RiskClassifierService(
        rule_engine=rule_engine,
        preprocessing=preprocessing,
        classifier=classifier,
        explainability=explainability,
    )


def get_storage(settings: Settings = Depends(get_settings)) -> StoragePort:
    """Returns SQLiteAdapter for facility-tier deployment, PostgreSQLAdapter
    otherwise. See D6 and D13.

    TODO(Phase 1-2): PostgreSQLAdapter branch currently raises at
    first use (see infrastructure/adapters/postgres_adapter.py TODOs) —
    acceptable for the Phase 1 facility-focused skeleton, must be
    resolved before Phase 2 district dashboard work.
    """
    if settings.app_env == "facility":
        return SQLiteAdapter(db_path=settings.sqlite_db_path)
    from embriai.infrastructure.adapters.postgres_adapter import PostgreSQLAdapter

    if settings.database_url is None:
        raise ValueError("database_url must be set when app_env is not 'facility'.")
    return PostgreSQLAdapter(dsn=settings.database_url)
