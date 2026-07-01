"""Unit tests for api/routers/classifications.py using FastAPI's
dependency_overrides — no real database, model, or auth involved. See
SYSTEM_DESIGN.md section 11.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from embriai.api.dependencies import get_risk_classifier_service, get_storage
from embriai.api.main import create_app
from embriai.core.models.risk_result import RiskResult, RiskSource, RiskTier
from embriai.core.services.risk_classifier import RiskClassifierService


class FakeStorage:
    def __init__(self) -> None:
        self.saved_visits = []
        self.saved_results = []

    async def save_visit(self, visit) -> None:  # type: ignore[no-untyped-def]
        self.saved_visits.append(visit)

    async def save_result(self, result) -> None:  # type: ignore[no-untyped-def]
        self.saved_results.append(result)

    async def get_result(self, result_id):  # type: ignore[no-untyped-def]
        for r in self.saved_results:
            if r.result_id == result_id:
                return r
        return None

    # remaining StoragePort methods unused by this test, omitted for brevity
    # in this fake — a stricter fake would implement the full protocol.


class FakeRiskClassifierService:
    def classify(self, visit) -> RiskResult:  # type: ignore[no-untyped-def]
        return RiskResult(
            visit_id=visit.visit_id,
            tier=RiskTier.LOW,
            confidence=0.9,
            source=RiskSource.XGBOOST,
            rules_triggered=[],
            contributing_factors=[],
            recommended_action="Continue routine ANC schedule.",
            model_version="test-v1",
        )


@pytest.fixture
def client() -> TestClient:
    app = create_app()
    fake_storage = FakeStorage()
    fake_classifier_service = FakeRiskClassifierService()

    app.dependency_overrides[get_storage] = lambda: fake_storage
    app.dependency_overrides[get_risk_classifier_service] = lambda: fake_classifier_service

    return TestClient(app)


class TestCreateClassification:
    def test_valid_submission_returns_risk_result(self, client: TestClient) -> None:
        payload = {
            "patient_id": str(uuid4()),
            "facility_id": str(uuid4()),
            "systolic_bp": 110,
            "diastolic_bp": 70,
            "recorded_by_device_id": str(uuid4()),
        }
        response = client.post("/api/v1/classifications", json=payload)
        assert response.status_code == 200
        body = response.json()
        assert body["tier"] == "low"
        assert body["source"] == "xgboost"

    def test_missing_required_field_returns_422_with_stable_error_code(
        self, client: TestClient
    ) -> None:
        payload = {"facility_id": str(uuid4())}  # missing patient_id, recorded_by_device_id
        response = client.post("/api/v1/classifications", json=payload)
        assert response.status_code == 422
        body = response.json()
        assert body["error_code"] == "VALIDATION_ERROR"


class TestGetClassification:
    def test_unknown_result_id_returns_404(self, client: TestClient) -> None:
        response = client.get(f"/api/v1/classifications/{uuid4()}")
        assert response.status_code == 404
        assert response.json()["error_code"] == "NOT_FOUND"
