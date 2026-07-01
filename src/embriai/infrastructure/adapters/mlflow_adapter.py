"""MLflowAdapter — ModelRegistryPort implementation.

See SYSTEM_DESIGN.md D10 (dual model lineage registry) and section 5.4
(drift monitoring, ±2 SD threshold).
"""

from __future__ import annotations

from embriai.core.ports.model_registry_port import ModelRegistryPort, ModelVersionInfo

try:
    import mlflow
    from mlflow.tracking import MlflowClient
except ImportError:  # pragma: no cover
    mlflow = None  # type: ignore[assignment]
    MlflowClient = None  # type: ignore[assignment, misc]


class MLflowAdapter:
    def __init__(self, tracking_uri: str) -> None:
        if mlflow is None:
            raise ImportError(
                "mlflow must be installed to use MLflowAdapter. "
                "Install with: pip install embriai[ml]"
            )
        mlflow.set_tracking_uri(tracking_uri)
        self._client = MlflowClient(tracking_uri=tracking_uri)

    def get_active_version(self, model_type: str, connectivity_tier: str) -> ModelVersionInfo:
        """TODO(Phase 3): implement against the real MLflow Model
        Registry once Phase 1 training (scripts/train_xgboost.py,
        scripts/train_ebm.py) has produced registered model versions.
        The `connectivity_tier` parameter exists because offline-tier
        facilities may run a smaller/quantised variant than
        always-on-tier facilities, per D7 — exact policy TBD with
        clinical governance group.
        """
        raise NotImplementedError(
            "TODO(Phase 3): implement once models are registered in MLflow."
        )

    def log_classification_distribution(
        self, facility_id: str, period: str, tier_counts: dict[str, int]
    ) -> None:
        """TODO(Phase 3): log via mlflow.log_metrics under a
        facility/period-scoped run, or a dedicated MLflow experiment for
        operational (vs. training) metrics — decision pending on whether
        MLflow or a simpler time-series store is more appropriate for
        ongoing operational monitoring vs. training experiment tracking.
        """
        raise NotImplementedError("TODO(Phase 3): implement drift-monitoring storage.")

    def check_drift(self, facility_id: str) -> bool:
        """TODO(Phase 3): implement the ±2 SD comparison against the
        facility's rolling baseline. See the TODO in
        core/ports/model_registry_port.py regarding baseline window
        definition — that decision blocks this implementation.
        """
        raise NotImplementedError("TODO(Phase 3): implement once baseline window is defined.")
