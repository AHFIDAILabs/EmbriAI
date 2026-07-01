"""Evaluation tests — model PERFORMANCE against target clinical metrics,
not code correctness. See SYSTEM_DESIGN.md roadmap (Phase 4) and concept
note section 3.0 target performance indicators.

This file is deliberately kept separate from tests/unit/ and
tests/integration/: a failure here means "the model isn't good enough
yet," not "the code is broken" — these are evaluated against the Phase 4
prospective validation dataset (n ~= 340), not synthetic fixtures, and
are expected to be skipped until that dataset exists.

TODO(Phase 4): replace skip markers with real assertions once
scripts/evaluate_model.py is implemented and a validated model + held-out
test set exist.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.skip(
    reason="TODO(Phase 4): requires trained model + prospective validation dataset."
)

SENSITIVITY_TARGET = 0.85
SPECIFICITY_TARGET = 0.88
KAPPA_TARGET = 0.70
RESPONSE_TIME_TARGET_SECONDS = 10.0


class TestTargetMetrics:
    def test_sensitivity_exceeds_target(self) -> None:
        """Concept note section 3.0: sensitivity >85% for High-risk
        classification against midwife reference assessment.
        """
        raise NotImplementedError

    def test_specificity_exceeds_target(self) -> None:
        raise NotImplementedError

    def test_cohens_kappa_exceeds_target(self) -> None:
        raise NotImplementedError

    def test_p95_response_time_under_target(self) -> None:
        """Concept note section 3.0 and SYSTEM_DESIGN.md section 9:
        p95 response latency target < 10 seconds end-to-end.
        """
        raise NotImplementedError
