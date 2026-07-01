"""EBMAdapter — InterpretML Explainable Boosting Machine implementation
of ClassifierPort and ExplainabilityPort.

See SYSTEM_DESIGN.md D3 (two-track explainability) and D10 (both model
lineages live in the same registry, deployed variant chosen by clinical
governance group via config, not code branch).

EBM is ante-hoc interpretable — the model's term contributions ARE the
explanation, no separate post-hoc explainer (like SHAP) is needed. This
is why explain() here is much simpler than in xgboost_adapter.py.
"""

from __future__ import annotations

from pathlib import Path

from embriai.core.models.risk_result import ContributingFactor, Direction
from embriai.core.ports.classifier_port import RawPrediction

try:
    import joblib
    from interpret.glassbox import ExplainableBoostingClassifier
except ImportError:  # pragma: no cover
    joblib = None  # type: ignore[assignment]
    ExplainableBoostingClassifier = None  # type: ignore[assignment, misc]

FEATURE_ORDER = (
    "systolic_bp",
    "diastolic_bp",
    "haemoglobin",
    "gestational_age_weeks",
    "weight_kg",
    "weight_gain_trajectory",
)

TIER_LABELS = ("low", "moderate", "high")


class EBMAdapter:
    """Implements ClassifierPort and ExplainabilityPort for the EBM
    regulatory-track model lineage. See module docstring.
    """

    def __init__(self, model: "ExplainableBoostingClassifier", version: str) -> None:
        self._model = model
        self._version = version

    @classmethod
    def from_artifact(cls, artifact_path: Path, version: str) -> "EBMAdapter":
        if joblib is None or ExplainableBoostingClassifier is None:
            raise ImportError(
                "interpret and joblib must be installed to use EBMAdapter. "
                "Install with: pip install embriai[ml]"
            )
        model = joblib.load(artifact_path)
        return cls(model=model, version=version)

    @property
    def model_type(self) -> str:
        return "ebm"

    @property
    def model_version(self) -> str:
        return self._version

    def predict(self, features: dict[str, float | int | str | None]) -> RawPrediction:
        feature_vector = self._to_feature_vector(features)
        # TODO(Phase 3): replace with real self._model.predict_proba()
        # call once a trained EBM artifact exists (scripts/train_ebm.py).
        probability = 0.5  # PLACEHOLDER
        predicted_index = 1  # PLACEHOLDER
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
        """EBM native term-contribution explanation.

        TODO(Phase 3): replace with real
        self._model.explain_local(feature_vector) call. EBM exposes
        per-feature additive term contributions directly — no
        post-hoc approximation needed, unlike SHAP on XGBoost.
        """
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
        return [float(features.get(name) or 0.0) for name in FEATURE_ORDER]
