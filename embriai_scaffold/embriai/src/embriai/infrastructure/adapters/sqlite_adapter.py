"""SQLiteAdapter — offline, facility-local StoragePort implementation.

See SYSTEM_DESIGN.md D6 (offline-first storage) and section 6.2
(database schema notes — AES-256 at the filesystem/file-handle level).

Synchronous from the local inference path's perspective (writes complete
in well under the <50ms budget implied by the <10s end-to-end target,
since there's no network round-trip) but exposes an async interface to
satisfy StoragePort, using a thread executor under the hood since
sqlite3 itself is synchronous.
"""

from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path
from uuid import UUID

from embriai.core.models.anc_visit import ANCVisit
from embriai.core.models.patient import Patient
from embriai.core.models.referral import Referral
from embriai.core.models.risk_result import RiskResult

# TODO(Phase 2): replace raw sqlite3 with pysqlcipher3 (or equivalent)
# for the AES-256-at-rest requirement in D6 / section 8. Raw sqlite3 is
# used here for the Phase 1 skeleton so the StoragePort contract and
# control flow can be exercised and unit/integration tested before the
# encryption-at-rest dependency is wired in.

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
    patient_id TEXT PRIMARY KEY,
    data TEXT NOT NULL,
    synced_at TEXT
);
CREATE TABLE IF NOT EXISTS visits (
    visit_id TEXT PRIMARY KEY,
    patient_id TEXT NOT NULL,
    data TEXT NOT NULL,
    synced_at TEXT
);
CREATE TABLE IF NOT EXISTS results (
    result_id TEXT PRIMARY KEY,
    visit_id TEXT NOT NULL,
    data TEXT NOT NULL,
    synced_at TEXT
);
CREATE TABLE IF NOT EXISTS referrals (
    referral_id TEXT PRIMARY KEY,
    visit_id TEXT NOT NULL,
    data TEXT NOT NULL,
    synced_at TEXT
);
"""


class SQLiteAdapter:
    """Facility-local StoragePort implementation. One instance per
    facility device.
    """

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._init_schema()

    def _init_schema(self) -> None:
        conn = sqlite3.connect(self._db_path)
        try:
            conn.executescript(SCHEMA)
            conn.commit()
        finally:
            conn.close()

    async def save_patient(self, patient: Patient) -> None:
        await self._run_sync(self._save_patient_sync, patient)

    def _save_patient_sync(self, patient: Patient) -> None:
        conn = sqlite3.connect(self._db_path)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO patients (patient_id, data, synced_at) "
                "VALUES (?, ?, NULL)",
                (str(patient.patient_id), patient.model_dump_json()),
            )
            conn.commit()
        finally:
            conn.close()

    async def get_patient(self, patient_id: UUID) -> Patient | None:
        return await self._run_sync(self._get_patient_sync, patient_id)

    def _get_patient_sync(self, patient_id: UUID) -> Patient | None:
        conn = sqlite3.connect(self._db_path)
        try:
            row = conn.execute(
                "SELECT data FROM patients WHERE patient_id = ?", (str(patient_id),)
            ).fetchone()
            return Patient.model_validate_json(row[0]) if row else None
        finally:
            conn.close()

    async def save_visit(self, visit: ANCVisit) -> None:
        await self._run_sync(self._save_visit_sync, visit)

    def _save_visit_sync(self, visit: ANCVisit) -> None:
        conn = sqlite3.connect(self._db_path)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO visits (visit_id, patient_id, data, synced_at) "
                "VALUES (?, ?, ?, NULL)",
                (str(visit.visit_id), str(visit.patient_id), visit.model_dump_json()),
            )
            conn.commit()
        finally:
            conn.close()

    async def get_visit(self, visit_id: UUID) -> ANCVisit | None:
        return await self._run_sync(self._get_visit_sync, visit_id)

    def _get_visit_sync(self, visit_id: UUID) -> ANCVisit | None:
        conn = sqlite3.connect(self._db_path)
        try:
            row = conn.execute(
                "SELECT data FROM visits WHERE visit_id = ?", (str(visit_id),)
            ).fetchone()
            return ANCVisit.model_validate_json(row[0]) if row else None
        finally:
            conn.close()

    async def get_visits_for_patient(self, patient_id: UUID) -> list[ANCVisit]:
        return await self._run_sync(self._get_visits_for_patient_sync, patient_id)

    def _get_visits_for_patient_sync(self, patient_id: UUID) -> list[ANCVisit]:
        conn = sqlite3.connect(self._db_path)
        try:
            rows = conn.execute(
                "SELECT data FROM visits WHERE patient_id = ? ORDER BY visit_id",
                (str(patient_id),),
            ).fetchall()
            return [ANCVisit.model_validate_json(r[0]) for r in rows]
        finally:
            conn.close()

    async def save_result(self, result: RiskResult) -> None:
        await self._run_sync(self._save_result_sync, result)

    def _save_result_sync(self, result: RiskResult) -> None:
        conn = sqlite3.connect(self._db_path)
        try:
            conn.execute(
                "INSERT INTO results (result_id, visit_id, data, synced_at) "
                "VALUES (?, ?, ?, NULL)",
                (str(result.result_id), str(result.visit_id), result.model_dump_json()),
            )
            conn.commit()
        finally:
            conn.close()

    async def get_result(self, result_id: UUID) -> RiskResult | None:
        return await self._run_sync(self._get_result_sync, result_id)

    def _get_result_sync(self, result_id: UUID) -> RiskResult | None:
        conn = sqlite3.connect(self._db_path)
        try:
            row = conn.execute(
                "SELECT data FROM results WHERE result_id = ?", (str(result_id),)
            ).fetchone()
            return RiskResult.model_validate_json(row[0]) if row else None
        finally:
            conn.close()

    async def save_referral(self, referral: Referral) -> None:
        await self._run_sync(self._save_referral_sync, referral)

    def _save_referral_sync(self, referral: Referral) -> None:
        conn = sqlite3.connect(self._db_path)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO referrals (referral_id, visit_id, data, synced_at) "
                "VALUES (?, ?, ?, NULL)",
                (str(referral.referral_id), str(referral.visit_id), referral.model_dump_json()),
            )
            conn.commit()
        finally:
            conn.close()

    async def get_unsynced_records(self) -> dict[str, list[UUID]]:
        return await self._run_sync(self._get_unsynced_records_sync)

    def _get_unsynced_records_sync(self) -> dict[str, list[UUID]]:
        conn = sqlite3.connect(self._db_path)
        try:
            result: dict[str, list[UUID]] = {}
            for table, key in (
                ("visits", "visit_id"),
                ("results", "result_id"),
                ("referrals", "referral_id"),
            ):
                rows = conn.execute(
                    f"SELECT {key} FROM {table} WHERE synced_at IS NULL"  # noqa: S608
                ).fetchall()
                result[table] = [UUID(r[0]) for r in rows]
            return result
        finally:
            conn.close()

    async def mark_synced(self, entity_type: str, entity_id: UUID) -> None:
        await self._run_sync(self._mark_synced_sync, entity_type, entity_id)

    def _mark_synced_sync(self, entity_type: str, entity_id: UUID) -> None:
        table_map = {"visits": "visit_id", "results": "result_id", "referrals": "referral_id"}
        key = table_map[entity_type]
        conn = sqlite3.connect(self._db_path)
        try:
            conn.execute(
                f"UPDATE {entity_type} SET synced_at = datetime('now') "  # noqa: S608
                f"WHERE {key} = ?",
                (str(entity_id),),
            )
            conn.commit()
        finally:
            conn.close()

    async def _run_sync(self, fn, *args):  # type: ignore[no-untyped-def]
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, fn, *args)
