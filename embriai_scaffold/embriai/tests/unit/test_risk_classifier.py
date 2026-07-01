"""Unit tests for core/services/risk_classifier.py — orchestration order.

Uses fake ClassifierPort/ExplainabilityPort implementations, per
SYSTEM_DESIGN.md section 11: this is what makes the rule-engine-overrides-
ML safety property (D2) independently testable without xgboost, SHAP, or
any real model installed.
"""

from __future__ import annotations

from uuid import uuid4

from embriai.core.models.anc_visit import ANCVisit
from embriai.core.models.risk_result import ContributingFactor, Direction, RiskSource, RiskTier
from embriai.core.ports.classifier_port import RawPrediction
from embriai.core.services.explainability import ExplainabilityService
from embriai.core.services.preprocessing import PreprocessingService
from embriai.core.services.risk_classifier import RiskClassifierService
from embriai.core.services.rule_engine import RuleEngineService

TEST_RULE_CONFIG = {
    "bp_systolic_threshold": 140,
    "bp_diastolic_threshold": 90,
    "haemoglobin_critical_threshold": 7.0,
    "preterm_weeks_threshold": 28,
    "high_risk_obstetric_history": ["prior_maternal_death"],
    "high_risk_symptoms": ["severe_headache"],
}


class FakeAlwaysLowClassifier:
    """A fake ClassifierPort that ALWAYS predicts Low-risk, regardless
    of input. Used to prove the rule engine can override it (D2).
    """

    model_type = "xgboost"
    model_version = "fake-v1"

    def predict(self, features: dict) -> RawPrediction:  # type: ignore[no-untyped-def]
        return RawPrediction(predicted_tier="low", raw_probability=0.95, is_calibrated=True)

    def explain(self, features: dict, prediction: RawPrediction) -> list[ContributingFactor]:  # type: ignore[no-untyped-def]
        return [
            ContributingFactor(
                variable_name="fake_var",
                contribution_value=0.1,
                direction=Direction.DECREASES_RISK,
            )
        ]


def _make_visit(**overrides):  # type: ignore[no-untyped-def]
    defaults = dict(
        patient_id=uuid4(),
        facility_id=uuid4(),
        recorded_by_device_id=uuid4(),
    )
    defaults.update(overrides)
    return ANCVisit(**defaults)


def _make_service(classifier=None) -> RiskClassifierService:  # type: ignore[no-untyped-def]
    classifier = classifier or FakeAlwaysLowClassifier()
    return RiskClassifierService(
        rule_engine=RuleEngineService(TEST_RULE_CONFIG),
        preprocessing=PreprocessingService(),
        classifier=classifier,
        explainability=ExplainabilityService(explainability_port=classifier),
    )


class TestRuleEngineOverridesModel:
    def test_hard_rule_forces_high_even_when_model_says_low(self) -> None:
        """THE central safety property of the whole system (D2). A
        classifier that always says Low must be overridden to High when
        a hard rule fires.
        """
        service = _make_service()
        visit = _make_visit(systolic_bp=160, diastolic_bp=100)  # triggers hypertension rule

        result = service.classify(visit)

        assert result.tier == RiskTier.HIGH
        assert result.source == RiskSource.RULE_ENGINE
        assert result.confidence is None
        assert len(result.rules_triggered) > 0

    def test_no_hard_rule_falls_through_to_model(self) -> None:
        service = _make_service()
        visit = _make_visit(
            systolic_bp=110,
            diastolic_bp=70,
            haemoglobin=12.0,
            obstetric_history=["uncomplicated"],
            gestational_age_weeks=20,
        )

        result = service.classify(visit)

        assert result.tier == RiskTier.LOW
        assert result.source == RiskSource.XGBOOST
        assert result.confidence == 0.95


class TestWithholdShortCircuitsBeforeModel:
    def test_withhold_never_reaches_classifier(self) -> None:
        class ExplodingClassifier(FakeAlwaysLowClassifier):
            def predict(self, features: dict) -> RawPrediction:  # type: ignore[no-untyped-def]
                raise AssertionError("Classifier must not be called when withholding.")

        service = _make_service(classifier=ExplodingClassifier())
        visit = _make_visit()  # everything missing -> withhold

        result = service.classify(visit)

        assert result.tier == RiskTier.WITHHELD
        assert result.confidence is None
