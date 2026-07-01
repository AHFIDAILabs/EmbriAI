"""ModelRegistryPort — interface for model versioning and drift
monitoring.

Implemented by infrastructure/adapters/mlflow_adapter.py. See
SYSTEM_DESIGN.md D10 and section 5.4 (drift monitoring).
"""

from __future__ import annotations

from typing import Protocol

from pydantic import BaseModel


class ModelVersionInfo(BaseModel):
    version_tag: str
    model_type: str  # "xgboost" | "ebm"
    validation_metrics: dict[str, float]  # {"sensitivity": .., "specificity": .., "kappa": ..}
    is_active: bool
    approved_by: str


class ModelRegistryPort(Protocol):
    def get_active_version(self, model_type: str, connectivity_tier: str) -> ModelVersionInfo:
        """Returns the currently active model version for a given model
        type and facility connectivity tier. The deployed variant
        (XGBoost vs EBM) is a clinical governance group decision per D10
        — this method reads that decision, it does not make it.
        """
        ...

    def log_classification_distribution(
        self, facility_id: str, period: str, tier_counts: dict[str, int]
    ) -> None:
        """Logs a facility's monthly risk-tier distribution for drift
        comparison against baseline. See SYSTEM_DESIGN.md section 5.4.
        """
        ...

    def check_drift(self, facility_id: str) -> bool:
        """Returns True if the current period's distribution deviates
        more than ±2 SD from the facility's rolling baseline.

        TODO(Phase 3): define the rolling baseline window (concept note
        doesn't specify — proposing trailing 6 months once enough data
        exists, falling back to cross-facility baseline during
        bootstrapping). Flag for clinical governance group sign-off.
        """
        ...
