#!/usr/bin/env python
"""Scheduled job: check classification-distribution drift per facility.
See SYSTEM_DESIGN.md section 5.4 (±2 SD threshold, human-gated alert,
NOT an automated retrain trigger).

Usage:
    python scripts/check_drift.py --facility-id <uuid>
    python scripts/check_drift.py --all-facilities

TODO(Phase 3): implement against ModelRegistryPort.check_drift() once
infrastructure/adapters/mlflow_adapter.py's check_drift method is
implemented (currently raises NotImplementedError pending the rolling-
baseline-window decision flagged in core/ports/model_registry_port.py).
"""

from __future__ import annotations

import argparse


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--facility-id", type=str, default=None)
    parser.add_argument("--all-facilities", action="store_true")
    args = parser.parse_args()

    if not args.facility_id and not args.all_facilities:
        parser.error("Specify --facility-id or --all-facilities")

    # TODO(Phase 3): for each target facility, call
    # ModelRegistryPort.check_drift(facility_id); if True, route an
    # alert to the clinical review queue per SYSTEM_DESIGN.md section 9
    # ("Drift alert -> routed to clinical review queue"). This script
    # must NEVER trigger an automated retrain — see section 5.4:
    # "Model retraining itself is always a human-gated action."
    print("TODO: implement drift check once ModelRegistryPort.check_drift is implemented.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
