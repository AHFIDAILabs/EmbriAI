#!/usr/bin/env python
"""Phase 0: assemble the retrospective ANC dataset for model training.

See SYSTEM_DESIGN.md roadmap table, Phase 0 row, and concept note
"Phase 0: Data governance ... retrospective dataset assembly."

Usage:
    python scripts/ingest_retrospective_data.py --source <path> --output <path>

TODO(Phase 0): this script is a skeleton pending:
  1. Confirmed source format(s) for retrospective facility records
     (likely paper-register digitisation output or an existing facility
     EMR export — not yet specified in the concept note).
  2. DPIA sign-off and DSA execution per facility BEFORE this script is
     run against real data (see SYSTEM_DESIGN.md section 8). This script
     must not be run against real patient data until those governance
     steps are complete — the CLI below raises by default and requires
     an explicit --i-confirm-governance-complete flag to proceed, as a
     deliberate friction point.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Path to source data export.")
    parser.add_argument("--output", type=Path, required=True, help="Path to write cleaned dataset.")
    parser.add_argument(
        "--i-confirm-governance-complete",
        action="store_true",
        help="Required flag confirming DPIA/DSA sign-off has occurred for this dataset's source facilities.",
    )
    args = parser.parse_args()

    if not args.i_confirm_governance_complete:
        print(
            "Refusing to proceed: --i-confirm-governance-complete not set.\n"
            "Per SYSTEM_DESIGN.md section 8, DPIA and per-facility DSAs must be "
            "completed (Phase 0) before any retrospective patient data is ingested.",
            file=sys.stderr,
        )
        return 1

    # TODO(Phase 0): implement real ingestion logic once source format
    # is confirmed with participating facilities.
    print(f"TODO: ingest from {args.source} -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
