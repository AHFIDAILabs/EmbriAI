"""PreprocessingService — MICE imputation, withhold-floor enforcement, and
the fuzzy borderline-value front-end.

See SYSTEM_DESIGN.md D4 (fuzzy front-end) and D5 (MICE + withhold floor).

This runs AFTER the rule engine (rule_engine.py) and BEFORE the ML
classifier. If the withhold condition is met, the caller
(risk_classifier.py) must short-circuit to a WITHHELD RiskResult and
never invoke the classifier.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from embriai.core.models.anc_visit import ANCVisit

# The five highest-weight variables per concept note section 6.0. Used by
# the withhold-floor check in D5. Mirrored in
# config/variable_weights.yaml — kept here as a fallback default so this
# module is testable without loading YAML, per the unit-testing
# philosophy in SYSTEM_DESIGN.md section 11.
DEFAULT_TOP_FIVE_WEIGHTED_FIELDS = (
    "systolic_bp",
    "diastolic_bp",
    "haemoglobin",
    "obstetric_history",
    "gestational_age_weeks",
)


@dataclass
class PreprocessingResult:
    """Output of the preprocessing pipeline.

    `withhold=True` means the caller MUST produce a WITHHELD RiskResult
    and MUST NOT call the classifier with `features` — `features` may be
    partially populated in this case but is not safe to use for
    inference.
    """

    features: dict[str, float | int | str | None]
    imputed_fields: list[str] = field(default_factory=list)
    withhold: bool = False
    withhold_reason: str | None = None


class PreprocessingService:
    """Wraps MICE imputation (D5) and the fuzzy borderline-value layer
    (D4). Both are applied only to ANCVisit instances that have already
    cleared the rule engine (i.e., no hard rule was triggered) — see
    `risk_classifier.py` for the orchestration order.
    """

    def __init__(
        self,
        top_weighted_fields: tuple[str, ...] = DEFAULT_TOP_FIVE_WEIGHTED_FIELDS,
        withhold_missing_threshold: int = 2,
    ) -> None:
        self._top_weighted_fields = top_weighted_fields
        self._withhold_missing_threshold = withhold_missing_threshold

    def run(self, visit: ANCVisit) -> PreprocessingResult:
        """Run the full preprocessing pipeline on a single visit.

        TODO(Phase 1): the actual MICE fit/transform requires a fitted
        IterativeImputer trained on the Phase 0 retrospective dataset —
        that fitted imputer is loaded via dependency injection in
        production (see api/dependencies.py), not constructed here. This
        method currently demonstrates the control flow (withhold check,
        field flagging, fuzzy calibration hook) with a placeholder
        imputation step.
        """
        raw_fields = self._to_raw_field_dict(visit)
        missing_top_weighted = [
            f for f in self._top_weighted_fields if raw_fields.get(f) in (None, [], "")
        ]

        if len(missing_top_weighted) > self._withhold_missing_threshold:
            return PreprocessingResult(
                features={},
                imputed_fields=[],
                withhold=True,
                withhold_reason=(
                    f"{len(missing_top_weighted)} of top "
                    f"{len(self._top_weighted_fields)} weighted variables missing: "
                    f"{missing_top_weighted}"
                ),
            )

        imputed_fields: list[str] = []
        features = dict(raw_fields)
        for field_name, value in raw_fields.items():
            if value in (None, [], ""):
                features[field_name] = self._impute_field(field_name, raw_fields)
                imputed_fields.append(field_name)

        features = self._apply_fuzzy_calibration(features)

        return PreprocessingResult(
            features=features,
            imputed_fields=imputed_fields,
            withhold=False,
        )

    def _to_raw_field_dict(self, visit: ANCVisit) -> dict[str, float | int | str | None]:
        return {
            "systolic_bp": visit.systolic_bp,
            "diastolic_bp": visit.diastolic_bp,
            "haemoglobin": visit.haemoglobin,
            "obstetric_history": ",".join(visit.obstetric_history) or None,
            "gestational_age_weeks": visit.gestational_age_weeks,
            "weight_kg": visit.weight_kg,
            "weight_gain_trajectory": visit.weight_gain_trajectory,
            "presenting_symptoms": ",".join(visit.presenting_symptoms) or None,
        }

    def _impute_field(
        self, field_name: str, raw_fields: dict[str, float | int | str | None]
    ) -> float | int | str | None:
        """TODO(Phase 1): replace with a real fitted
        sklearn.experimental.IterativeImputer call. This placeholder
        exists only so the control-flow and flagging behaviour
        (D5's central requirement) is correct and testable before the
        Phase 0 dataset is available to fit a real imputer on.
        """
        # Placeholder: no-op, returns None. A real implementation must
        # never silently return a fabricated clinical value without this
        # being explicitly understood as MICE's job, not a magic default.
        return None

    def _apply_fuzzy_calibration(
        self, features: dict[str, float | int | str | None]
    ) -> dict[str, float | int | str | None]:
        """TODO(Phase 1): replace with scikit-fuzzy or custom NumPy
        membership functions per D4. Specifically must handle the BP
        139/89 example from the concept note — i.e. values within a
        clinically meaningful margin of a hard threshold should be
        calibrated into the feature space smoothly, not binarized at
        the threshold edge. Returns features unchanged for now.
        """
        return features
