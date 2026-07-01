#!/usr/bin/env python
"""Orchestrate a federated learning round across the 8 FCT validation
facilities. See SYSTEM_DESIGN.md D8 and section 5.2.

Usage:
    python scripts/run_federated_round.py --num-rounds 5

TODO(Phase 3-4): pending FlowerServerCoordinator.run() implementation
(infrastructure/adapters/flower_adapter.py) — see that module's
docstring for the tree-based-FL technical risk flagged for early
investigation.
"""

from __future__ import annotations

import argparse

from embriai.infrastructure.adapters.flower_adapter import FlowerServerCoordinator


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--num-rounds", type=int, default=5)
    parser.add_argument("--min-facilities", type=int, default=8)
    args = parser.parse_args()

    coordinator = FlowerServerCoordinator(
        num_rounds=args.num_rounds, min_facilities=args.min_facilities
    )
    coordinator.run()  # currently raises NotImplementedError — see module docstring
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
