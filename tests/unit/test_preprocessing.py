"""Unit tests for core/services/preprocessing.py — D4/D5.

Focus is on the withhold-floor control flow (D5's central safety
requirement), since the actual MICE/fuzzy implementations are still
TODO placeholders (see preprocessing.py docstrings). These tests are
written to keep passing once the real implementations land, since they
assert behaviour, not placeholder internals.
"""

from __future__ import annotations

from uuid import uuid4

from embriai.core.models.anc_visit import ANCVisit
from embriai.core.services.preprocessing import PreprocessingService


def _make_visit(**overrides):  # type: ignore[no-untyped-def]
    defaults = dict(
        patient_id=uuid4(),
        facility_id=uuid4(),
        recorded_by_device_id=uuid4(),
    )
    defaults.update(overrides)
    return ANCVisit(**defaults)


class TestWithholdFloor:
    def test_all_top_weighted_fields_present_does_not_withhold(self) -> None:
        service = PreprocessingService()
        visit = _make_visit(
            systolic_bp=120,
            diastolic_bp=80,
            haemoglobin=11.0,
            obstetric_history=["uncomplicated"],
            gestational_age_weeks=20,
        )
        result = service.run(visit)
        assert result.withhold is False

    def test_three_of_five_top_weighted_missing_triggers_withhold(self) -> None:
        """D5: 'If more than two of the five highest-weight variables
        are missing, the system withholds classification.'
        """
        service = PreprocessingService()
        visit = _make_visit(
            systolic_bp=120,
            diastolic_bp=80,
            # haemoglobin missing
            # obstetric_history missing (empty list)
            # gestational_age_weeks missing
        )
        result = service.run(visit)
        assert result.withhold is True
        assert result.withhold_reason is not None

    def test_exactly_two_missing_does_not_withhold(self) -> None:
        """Boundary: 'more than two' means exactly two missing is still
        allowed through.
        """
        service = PreprocessingService()
        visit = _make_visit(
            systolic_bp=120,
            diastolic_bp=80,
            haemoglobin=11.0,
            # obstetric_history missing
            # gestational_age_weeks missing
        )
        result = service.run(visit)
        assert result.withhold is False

    def test_withheld_result_returns_empty_features(self) -> None:
        service = PreprocessingService()
        visit = _make_visit()  # everything missing
        result = service.run(visit)
        assert result.withhold is True
        assert result.features == {}


class TestImputedFieldFlagging:
    def test_missing_non_critical_field_is_flagged_when_imputed(self) -> None:
        service = PreprocessingService()
        visit = _make_visit(
            systolic_bp=120,
            diastolic_bp=80,
            haemoglobin=11.0,
            obstetric_history=["uncomplicated"],
            gestational_age_weeks=20,
            # weight_kg missing — not a top-5 field, should be imputed + flagged
        )
        result = service.run(visit)
        assert result.withhold is False
        assert "weight_kg" in result.imputed_fields
