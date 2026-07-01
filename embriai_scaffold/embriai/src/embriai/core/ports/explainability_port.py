"""ExplainabilityPort — interface for surfacing per-variable contributions.

Implemented inside xgboost_adapter.py (via SHAP) and ebm_adapter.py (via
EBM's native ante-hoc term contributions). See SYSTEM_DESIGN.md D3.
"""

from __future__ import annotations

from typing import Protocol

from embriai.core.models.risk_result import ContributingFactor
from embriai.core.ports.classifier_port import RawPrediction


class ExplainabilityPort(Protocol):
    def explain(
        self,
        features: dict[str, float | int | str | None],
        prediction: RawPrediction,
    ) -> list[ContributingFactor]:
        """Return per-variable contributions for a single prediction.

        For XGBoost: SHAP values, converted to ContributingFactor with
        direction derived from the sign of the SHAP value.
        For EBM: native term contributions, already directionally signed.

        TODO(Phase 1): decide on a minimum |contribution_value| threshold
        below which factors are not surfaced to the health worker, to
        avoid noise in the UI (concept note doesn't specify this — flag
        for clinical governance group input).
        """
        ...
