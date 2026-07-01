"""Integration test for infrastructure/adapters/postgres_adapter.py.

TODO(Phase 1-2): currently skipped — PostgreSQLAdapter methods raise
NotImplementedError pending the driver/ORM decision (see that module's
docstring). This file is scaffolded now so the test suite shape matches
SYSTEM_DESIGN.md section 11's project structure, and so CI's coverage
target calculation already accounts for this file's eventual content.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.skip(
    reason="TODO(Phase 1-2): PostgreSQLAdapter pending driver/ORM choice."
)


class TestPostgreSQLAdapterVisits:
    async def test_save_and_get_visit_roundtrip(self) -> None:
        raise NotImplementedError
