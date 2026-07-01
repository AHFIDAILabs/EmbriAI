"""Shared pytest fixtures/config. See pyproject.toml [tool.pytest.ini_options]
for asyncio_mode setting (auto), which is why test_sqlite_adapter.py's
async test methods don't need individual @pytest.mark.asyncio decorators
duplicated beyond the class-level marker already present.
"""
