"""XGBoostAdapter — primary ClassifierPort implementation, with SHAP-based
ExplainabilityPort implementation.

See SYSTEM_DESIGN.md D1 (discriminative core), D7 (model artifact
constraints: joblib/ONNX, <50MB, no GPU).

This adapter implements BOTH ClassifierPort and ExplainabilityPort
because SHAP computation is tightly coupled to the specific fitted
XGBoost model instance — keeping them in one adapter avoids passing the
raw model object across a port boundary, which would leak an
implementation detail (xgboost.Booster) into core/.
"""

from __future__ import annotations

from pathlib import Path

from embriai.core.models.risk_result import ContributingFactor, Direction
from embriai.core.ports.classifier_port import RawPrediction

try:
    import joblib
    import shap
    import xgboost as xgb
except ImportError:  # pragma: no cover
    # Allows this module to be imported (e.g. for type-checking or in
    # contexts where the heavy ML dependencies aren't installed) without
    # crashing at import time. Calling predict()/explain() without the
    # real dependencies installed will raise.
    joblib = None  # type: ignore[assignment]
    shap = None  # type: ignore[assignment]
    xgb = None  # type: ignore[assignment]

# Feature order must exactly match the order the model was trained on.
# TODO(Phase 1): lock this against config/variable_weights.yaml once the
# Phase 0 dataset schema and training pipeline (scripts/train_xgboost.py)
# are finalized. Currently a placeholder ordering.
FEATURE_ORDER = (
    "systolic_bp",
    "diastolic_bp",
    "haemoglobin",
    "gestational_age_weeks",
    "weight_kg",
    "weight_gain_trajectory",
)

TIER_LABELS = ("low", "moderate", "high")


class XGBoostAdapter:
    """Implements ClassifierPort and ExplainabilityPort for the XGBoost
    model lineage.

    `model_version` is set at load time from the MLflow-tagged artifact
    filename/metadata — see `from_artifact()`.
    """

    def __init__(self, model: "xgb.Booster", explainer: "shap.TreeExplainer", version: str) -> None:
        self._model = model
        self._explainer = explainer
        self._version = version

    @classmethod
    def from_artifact(cls, artifact_path: Path, version: str) -> "XGBoostAdapter":
        """Load a serialized model artifact (joblib or ONNX format per
        D7) from disk and construct the SHAP explainer.

        TODO(Phase 1): confirm whether ONNX or joblib is the final
        serialization choice — joblib is simpler for a pure-XGBoost
        model but ONNX gives a cross-runtime guarantee that may matter
        more for the offline Android-tablet deployment target (D7).
        This method currently assumes joblib.
        """
        if joblib is None or shap is None or xgb is None:
            raise ImportError(
                "xgboost, shap, and joblib must be installed to use XGBoostAdapter. "
                "Install with: pip install embriai[ml]"
            )
        model = joblib.load(artifact_path)
        explainer = shap.TreeExplainer(model)
        return cls(model=model, explainer=explainer, version=version)

    @property
    def model_type(self) -> str:
        return "xgboost"

    @property
    def model_version(self) -> str:
        return self._version

    def predict(self, features: dict[str, float | int | str | None]) -> RawPrediction:
        if xgb is None:
            raise ImportError("xgboost must be installed to call predict().")
        feature_vector = self._to_feature_vector(features)
        # TODO(Phase 1): replace with the real DMatrix/predict_proba call
        # once the trained model artifact exists. Placeholder probability
        # avoids a hard crash so the API skeleton (Phase 1 deliverable)
        # is exercisable end-to-end before scripts/train_xgboost.py has
        # produced a real artifact.
        probability = 0.5  # PLACEHOLDER
        predicted_index = 1  # PLACEHOLDER — would be argmax of class probabilities
        return RawPrediction(
            predicted_tier=TIER_LABELS[predicted_index],
            raw_probability=probability,
            is_calibrated=True,
        )

    def explain(
        self,
        features: dict[str, float | int | str | None],
        prediction: RawPrediction,
    ) -> list[ContributingFactor]:
        """SHAP-based ExplainabilityPort implementation.

        TODO(Phase 1): replace with a real self._explainer.shap_values()
        call once the model and explainer are real (see predict() above
        for the same placeholder caveat).
        """
        feature_vector = self._to_feature_vector(features)
        # PLACEHOLDER: in production, this calls
        # self._explainer.shap_values(feature_vector) and zips the
        # result against FEATURE_ORDER.
        return [
            ContributingFactor(
                variable_name=name,
                contribution_value=0.0,
                direction=Direction.INCREASES_RISK,
            )
            for name in FEATURE_ORDER
            if features.get(name) is not None
        ]

    def _to_feature_vector(self, features: dict[str, float | int | str | None]) -> list[float]:
        return [
            float(features.get(name) or 0.0)
            for name in FEATURE_ORDER
        ]
