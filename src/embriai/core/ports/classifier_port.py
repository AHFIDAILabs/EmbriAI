"""ClassifierPort — the interface every ML classifier adapter must satisfy.

Implemented by:
  - infrastructure/adapters/xgboost_adapter.py  (primary, D1/D10)
  - infrastructure/adapters/ebm_adapter.py       (glass-box alternative, D3/D10)

See SYSTEM_DESIGN.md D1, D3, D10.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Protocol

from pydantic import BaseModel, Field


class RawPrediction(BaseModel):
    """The unprocessed output of a classifier, before calibration is
    applied by the calling service. Calibration (Platt/isotonic, D-tech
    table row "Calibration") is expected to be baked into the served
    model artifact itself in most cases — this field exists to make that
    explicit and testable rather than assumed.
    """

    predicted_tier: str = Field(..., description="One of: low, moderate, high")
    raw_probability: float = Field(..., ge=0.0, le=1.0)
    is_calibrated: bool = Field(
        default=True,
        description="False if the adapter returns raw, uncalibrated model output.",
    )


class ClassifierPort(Protocol):
    """Protocol (structural interface) for ML risk classifiers.

    Using typing.Protocol rather than ABC here so adapters don't need to
    explicitly subclass this — useful for keeping infrastructure/adapters/
    free of any import of core/ports/ at runtime if desired, while still
    getting static type checking via mypy.
    """

    @property
    def model_type(self) -> str:
        """Returns 'xgboost' or 'ebm' — used to populate RiskResult.source."""
        ...

    @property
    def model_version(self) -> str:
        """MLflow registry version tag for the currently loaded model."""
        ...

    def predict(self, features: dict[str, float | int | str | None]) -> RawPrediction:
        """Run inference on a single feature vector.

        `features` is the preprocessed (MICE-imputed, fuzzy-calibrated)
        feature dict produced by
        `core.services.preprocessing.PreprocessingService.run()`.

        TODO(Phase 1): finalize exact feature key names against
        config/variable_weights.yaml once the Phase 1 dataset schema is
        locked.
        """
        ...


class BaseClassifierAdapter(ABC):
    """Optional ABC base class adapters MAY inherit from for shared
    loading/caching logic (e.g. lazy model artifact loading). Not
    required — ClassifierPort (the Protocol above) is the actual contract
    core/services/ depends on.
    """

    @abstractmethod
    def predict(self, features: dict[str, float | int | str | None]) -> RawPrediction: ...
