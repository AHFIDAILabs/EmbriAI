"""RiskClassifierService — orchestrates the full classification pipeline.

See SYSTEM_DESIGN.md section 4.2 (request/data flow). Order of
operations is the architectural contract of this whole system:

    1. RuleEngineService.evaluate()   — can short-circuit to HIGH
    2. PreprocessingService.run()     — can short-circuit to WITHHELD
    3. ClassifierPort.predict()       — only reached if 1 and 2 both pass
    4. ExplainabilityService.explain()

This file must never reorder these steps. Step 1 must always run before
step 3 — see D2 in SYSTEM_DESIGN.md for why.
"""

from __future__ import annotations

from embriai.core.models.anc_visit import ANCVisit
from embriai.core.models.risk_result import RiskResult, RiskSource, RiskTier
from embriai.core.ports.classifier_port import ClassifierPort
from embriai.core.services.explainability import ExplainabilityService
from embriai.core.services.preprocessing import PreprocessingService
from embriai.core.services.rule_engine import RuleEngineService

# TODO(Phase 1, clinical governance review): recommended_action strings
# are placeholders pending sign-off on exact wording from the clinical
# advisory group, and must be run through the i18n layer (D9) before
# reaching the UI — this service returns the canonical English key; the
# api/middleware/i18n.py layer is responsible for localisation, not this
# service.
RECOMMENDED_ACTIONS = {
    RiskTier.HIGH: "Refer immediately to next-level facility.",
    RiskTier.MODERATE: "Schedule follow-up visit within 1 week; monitor flagged variables.",
    RiskTier.LOW: "Continue routine ANC schedule.",
    RiskTier.WITHHELD: "Re-measure flagged variables before classification can proceed.",
}


class RiskClassifierService:
    def __init__(
        self,
        rule_engine: RuleEngineService,
        preprocessing: PreprocessingService,
        classifier: ClassifierPort,
        explainability: ExplainabilityService,
    ) -> None:
        self._rule_engine = rule_engine
        self._preprocessing = preprocessing
        self._classifier = classifier
        self._explainability = explainability

    def classify(self, visit: ANCVisit) -> RiskResult:
        """Run the full pipeline for a single ANC visit. See module
        docstring — step order is not negotiable.
        """
        rule_result = self._rule_engine.evaluate(visit)
        if rule_result.triggered:
            return RiskResult(
                visit_id=visit.visit_id,
                tier=RiskTier.HIGH,
                confidence=None,
                source=RiskSource.RULE_ENGINE,
                rules_triggered=rule_result.rules_triggered,
                contributing_factors=[],
                recommended_action=RECOMMENDED_ACTIONS[RiskTier.HIGH],
                model_version=None,
            )

        preprocessing_result = self._preprocessing.run(visit)
        if preprocessing_result.withhold:
            return RiskResult(
                visit_id=visit.visit_id,
                tier=RiskTier.WITHHELD,
                confidence=None,
                source=RiskSource.RULE_ENGINE,  # withheld is a deterministic, not ML, outcome
                rules_triggered=[f"withheld:{preprocessing_result.withhold_reason}"],
                contributing_factors=[],
                recommended_action=RECOMMENDED_ACTIONS[RiskTier.WITHHELD],
                model_version=None,
            )

        raw_prediction = self._classifier.predict(preprocessing_result.features)
        contributing_factors = self._explainability.explain(
            preprocessing_result.features, raw_prediction
        )

        tier = RiskTier(raw_prediction.predicted_tier)
        source = RiskSource(self._classifier.model_type)

        return RiskResult(
            visit_id=visit.visit_id,
            tier=tier,
            confidence=raw_prediction.raw_probability,
            source=source,
            rules_triggered=[],
            contributing_factors=contributing_factors,
            recommended_action=RECOMMENDED_ACTIONS[tier],
            model_version=self._classifier.model_version,
        )
