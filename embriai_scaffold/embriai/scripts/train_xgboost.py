#!/usr/bin/env python
"""Phase 1: train the primary XGBoost classifier with SHAP
explainability. See SYSTEM_DESIGN.md section 5.1 (training pipeline) and
D1.

Usage:
    python scripts/train_xgboost.py --data <path> --output-dir <path>

TODO(Phase 1): full implementation pending the Phase 0 dataset
(scripts/ingest_retrospective_data.py output) and the clinical
annotation panel's risk-tier labels. This script currently documents the
intended pipeline stages as a skeleton.
"""

from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="Labelled training dataset.")
    parser.add_argument("--output-dir", type=Path, required=True, help="Where to write the model artifact.")
    parser.add_argument(
        "--target-size-mb", type=int, default=50, help="Model artifact size budget per D7."
    )
    args = parser.parse_args()

    # TODO(Phase 1) pipeline stages, per SYSTEM_DESIGN.md section 5.1:
    #   1. Load labelled dataset (stratified by facility to avoid leakage)
    #   2. Train/validation/test split
    #   3. xgboost.XGBClassifier fit, with hyperparameter search
    #   4. Calibrate with sklearn.calibration.CalibratedClassifierCV
    #      (Platt or isotonic, per D-tech-table "Calibration" row)
    #   5. Compute SHAP TreeExplainer, validate explanation sanity
    #   6. Evaluate against target metrics (scripts/evaluate_model.py)
    #   7. Serialize via joblib, assert artifact size < args.target_size_mb
    #   8. Register in MLflow (infrastructure/adapters/mlflow_adapter.py)
    print(f"TODO: train XGBoost on {args.data}, output to {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
