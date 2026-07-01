"""ExplainabilityService — thin orchestration wrapper around
ExplainabilityPort.

See SYSTEM_DESIGN.md D3. This service exists (rather than calling
ExplainabilityPort directly from risk_classifier.py) so that any
future cross-cutting behaviour — e.g. the contribution-value noise
threshold flagged as a TODO in explainability_port.py — has a single
place to live without touching the orchestration logic in
risk_classifier.py.
"""

from __future__ import annotations

from embriai.core.models.risk_result import ContributingFactor
from embriai.core.ports.classifier_port import RawPrediction
from embriai.core.ports.explainability_port import ExplainabilityPort


class ExplainabilityService:
    def __init__(self, explainability_port: ExplainabilityPort) -> None:
        self._port = explainability_port

    def explain(
        self,
        features: dict[str, float | int | str | None],
        prediction: RawPrediction,
    ) -> list[ContributingFactor]:
        return self._port.explain(features, prediction)
