"""Unit tests for core/services/rule_engine.py.

This is the most important test file in the repository — see
SYSTEM_DESIGN.md D2. These tests use zero real infrastructure (no DB, no
model, no network), which is the whole point of the hexagonal
architecture: the safety-critical rule engine is verifiable in complete
isolation.
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from embriai.core.models.anc_visit import ANCVisit
from embriai.core.services.rule_engine import RuleEngineService

TEST_RULE_CONFIG = {
    "bp_systolic_threshold": 140,
    "bp_diastolic_threshold": 90,
    "haemoglobin_critical_threshold": 7.0,
    "preterm_weeks_threshold": 28,
    "high_risk_obstetric_history": ["prior_maternal_death"],
    "high_risk_symptoms": ["severe_headache"],
}


def _make_visit(**overrides) -> ANCVisit:  # type: ignore[no-untyped-def]
    defaults = dict(
        patient_id=uuid4(),
        facility_id=uuid4(),
        recorded_by_device_id=uuid4(),
    )
    defaults.update(overrides)
    return ANCVisit(**defaults)


class TestHypertensionRule:
    def test_high_systolic_triggers_rule(self) -> None:
        engine = RuleEngineService(TEST_RULE_CONFIG)
        visit = _make_visit(systolic_bp=145, diastolic_bp=80)
        result = engine.evaluate(visit)
        assert result.triggered is True
        assert "systolic_bp>=140" in result.rules_triggered

    def test_normal_bp_does_not_trigger(self) -> None:
        engine = RuleEngineService(TEST_RULE_CONFIG)
        visit = _make_visit(systolic_bp=110, diastolic_bp=70)
        result = engine.evaluate(visit)
        assert result.triggered is False

    def test_threshold_boundary_is_inclusive(self) -> None:
        """BP exactly at 140/90 must trigger — '>=' per concept note."""
        engine = RuleEngineService(TEST_RULE_CONFIG)
        visit = _make_visit(systolic_bp=140, diastolic_bp=80)
        result = engine.evaluate(visit)
        assert result.triggered is True


class TestSevereAnaemiaRule:
    def test_low_haemoglobin_triggers_rule(self) -> None:
        engine = RuleEngineService(TEST_RULE_CONFIG)
        visit = _make_visit(haemoglobin=6.5)
        result = engine.evaluate(visit)
        assert result.triggered is True
        assert any("haemoglobin" in r for r in result.rules_triggered)

    def test_borderline_haemoglobin_does_not_trigger(self) -> None:
        engine = RuleEngineService(TEST_RULE_CONFIG)
        visit = _make_visit(haemoglobin=7.0)  # exactly at threshold, rule is '<'
        result = engine.evaluate(visit)
        assert result.triggered is False


class TestObstetricHistoryRule:
    def test_prior_maternal_death_triggers_rule(self) -> None:
        engine = RuleEngineService(TEST_RULE_CONFIG)
        visit = _make_visit(obstetric_history=["prior_maternal_death"])
        result = engine.evaluate(visit)
        assert result.triggered is True

    def test_unlisted_history_item_does_not_trigger(self) -> None:
        engine = RuleEngineService(TEST_RULE_CONFIG)
        visit = _make_visit(obstetric_history=["uncomplicated_prior_birth"])
        result = engine.evaluate(visit)
        assert result.triggered is False


class TestPretermWithSymptomsRule:
    def test_preterm_with_high_risk_symptom_triggers(self) -> None:
        engine = RuleEngineService(TEST_RULE_CONFIG)
        visit = _make_visit(
            gestational_age_weeks=24, presenting_symptoms=["severe_headache"]
        )
        result = engine.evaluate(visit)
        assert result.triggered is True

    def test_preterm_without_symptoms_does_not_trigger(self) -> None:
        engine = RuleEngineService(TEST_RULE_CONFIG)
        visit = _make_visit(gestational_age_weeks=24, presenting_symptoms=[])
        result = engine.evaluate(visit)
        assert result.triggered is False

    def test_symptom_without_preterm_does_not_trigger(self) -> None:
        engine = RuleEngineService(TEST_RULE_CONFIG)
        visit = _make_visit(
            gestational_age_weeks=36, presenting_symptoms=["severe_headache"]
        )
        result = engine.evaluate(visit)
        assert result.triggered is False


class TestMultipleSimultaneousTriggers:
    def test_all_triggered_rules_are_recorded(self) -> None:
        """Critical for audit trail completeness — see D2."""
        engine = RuleEngineService(TEST_RULE_CONFIG)
        visit = _make_visit(
            systolic_bp=150,
            haemoglobin=6.0,
            obstetric_history=["prior_maternal_death"],
        )
        result = engine.evaluate(visit)
        assert result.triggered is True
        assert len(result.rules_triggered) >= 3


class TestMissingDataDoesNotFalselyTrigger:
    """A missing field must never be treated as a triggering value —
    that is preprocessing.py's job (D5), not rule_engine.py's.
    """

    def test_all_fields_missing_does_not_trigger(self) -> None:
        engine = RuleEngineService(TEST_RULE_CONFIG)
        visit = _make_visit()  # no clinical fields set
        result = engine.evaluate(visit)
        assert result.triggered is False
        assert result.rules_triggered == []
