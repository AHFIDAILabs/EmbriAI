#!/usr/bin/env python
"""Seed the 8 FCT validation facilities referenced throughout the
concept note (e.g. section 3.0 target performance indicators, section
5.6 federated learning setup, Phase 4 prospective validation).

Usage:
    python scripts/seed_facilities.py --config <path-to-facilities.yaml>

TODO(Phase 0-1): the actual list of 8 FCT PHC facilities participating
in validation is not named in the concept note and must be confirmed
with NPHCDA/FCT health authorities before this script can be run for
real. A facilities.yaml template is expected at
config/facilities.seed.yaml (not yet created) once that list is
confirmed.
"""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

import yaml

from embriai.config.settings import get_settings
from embriai.core.models.facility import ConnectivityTier, Facility
from embriai.infrastructure.adapters.sqlite_adapter import SQLiteAdapter


async def seed(config_path: Path) -> None:
    if not config_path.exists():
        raise FileNotFoundError(
            f"{config_path} not found. TODO(Phase 0-1): create this file once the "
            "8 FCT validation facility list is confirmed with NPHCDA."
        )

    with config_path.open(encoding="utf-8") as f:
        facilities_raw = yaml.safe_load(f)

    settings = get_settings()
    storage = SQLiteAdapter(db_path=settings.sqlite_db_path)

    # TODO(Phase 1): StoragePort currently has no save_facility method —
    # add one alongside the facility onboarding / auth work (see
    # api/middleware/auth.py TODO). This loop is illustrative pending
    # that.
    for entry in facilities_raw.get("facilities", []):
        facility = Facility(
            name=entry["name"],
            state=entry["state"],
            lga=entry["lga"],
            connectivity_tier=ConnectivityTier(entry["connectivity_tier"]),
            device_credential_hash=entry["device_credential_hash"],
        )
        print(f"TODO: persist facility {facility.name} (StoragePort.save_facility not yet defined)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("./src/embriai/config/facilities.seed.yaml"),
    )
    args = parser.parse_args()
    asyncio.run(seed(args.config))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
