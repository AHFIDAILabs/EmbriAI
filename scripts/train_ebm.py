#!/usr/bin/env python
"""Phase 3: train the EBM glass-box regulatory-track classifier. See
SYSTEM_DESIGN.md section 5.1 and D3/D10.

Usage:
    python scripts/train_ebm.py --data <path> --output-dir <path>

TODO(Phase 3): full implementation pending the same labelled dataset
used in scripts/train_xgboost.py, so the two lineages are trained on
identical splits for fair comparison at validation milestones (D10).
"""

from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    # TODO(Phase 3): interpret.glassbox.ExplainableBoostingClassifier fit,
    # using the SAME train/val/test split as scripts/train_xgboost.py.
    # EBM is ante-hoc interpretable, so no separate SHAP step is needed —
    # see infrastructure/adapters/ebm_adapter.py for the explain() path.
    print(f"TODO: train EBM on {args.data}, output to {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
