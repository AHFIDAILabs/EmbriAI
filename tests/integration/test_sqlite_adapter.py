"""Integration test for infrastructure/adapters/sqlite_adapter.py against
a real (temporary) SQLite file. See SYSTEM_DESIGN.md section 11: this
test belongs in tests/integration/, not tests/unit/, because it exercises
a real adapter rather than a mocked port.
"""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest

from embriai.core.models.anc_visit import ANCVisit
from embriai.core.models.risk_result import RiskResult, RiskSource, RiskTier
from embriai.infrastructure.adapters.sqlite_adapter import SQLiteAdapter


@pytest.fixture
def adapter(tmp_path: Path) -> SQLiteAdapter:
    return SQLiteAdapter(db_path=tmp_path / "test.db")


@pytest.mark.asyncio
class TestSQLiteAdapterVisits:
    async def test_save_and_get_visit_roundtrip(self, adapter: SQLiteAdapter) -> None:
        visit = ANCVisit(
            patient_id=uuid4(),
            facility_id=uuid4(),
            recorded_by_device_id=uuid4(),
            systolic_bp=120,
        )
        await adapter.save_visit(visit)
        fetched = await adapter.get_visit(visit.visit_id)
        assert fetched is not None
        assert fetched.visit_id == visit.visit_id
        assert fetched.systolic_bp == 120

    async def test_get_unknown_visit_returns_none(self, adapter: SQLiteAdapter) -> None:
        assert await adapter.get_visit(uuid4()) is None

    async def test_get_visits_for_patient(self, adapter: SQLiteAdapter) -> None:
        patient_id = uuid4()
        v1 = ANCVisit(patient_id=patient_id, facility_id=uuid4(), recorded_by_device_id=uuid4())
        v2 = ANCVisit(patient_id=patient_id, facility_id=uuid4(), recorded_by_device_id=uuid4())
        await adapter.save_visit(v1)
        await adapter.save_visit(v2)

        visits = await adapter.get_visits_for_patient(patient_id)
        assert len(visits) == 2


@pytest.mark.asyncio
class TestSQLiteAdapterResults:
    async def test_save_and_get_result_roundtrip(self, adapter: SQLiteAdapter) -> None:
        result = RiskResult(
            visit_id=uuid4(),
            tier=RiskTier.HIGH,
            confidence=None,
            source=RiskSource.RULE_ENGINE,
            rules_triggered=["systolic_bp>=140"],
            recommended_action="Refer immediately.",
        )
        await adapter.save_result(result)
        fetched = await adapter.get_result(result.result_id)
        assert fetched is not None
        assert fetched.tier == RiskTier.HIGH
        assert fetched.rules_triggered == ["systolic_bp>=140"]


@pytest.mark.asyncio
class TestSQLiteAdapterSyncTracking:
    async def test_unsynced_records_include_newly_saved_visit(
        self, adapter: SQLiteAdapter
    ) -> None:
        visit = ANCVisit(patient_id=uuid4(), facility_id=uuid4(), recorded_by_device_id=uuid4())
        await adapter.save_visit(visit)

        unsynced = await adapter.get_unsynced_records()
        assert visit.visit_id in unsynced["visits"]

    async def test_mark_synced_removes_from_unsynced(self, adapter: SQLiteAdapter) -> None:
        visit = ANCVisit(patient_id=uuid4(), facility_id=uuid4(), recorded_by_device_id=uuid4())
        await adapter.save_visit(visit)
        await adapter.mark_synced("visits", visit.visit_id)

        unsynced = await adapter.get_unsynced_records()
        assert visit.visit_id not in unsynced["visits"]
