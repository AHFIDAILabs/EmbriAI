"""Ports — abstract interfaces implemented by infrastructure/adapters/.

Nothing in this package imports any concrete library (no xgboost, no
sqlalchemy, no fastapi). That is the whole point: `core/services/` depends
only on these interfaces, which lets the safety-critical logic in
`rule_engine.py` and `risk_classifier.py` be unit-tested with fakes,
with zero real model, database, or network involved.

See SYSTEM_DESIGN.md section 11 for the architectural rationale.
"""

from embriai.core.ports.classifier_port import ClassifierPort, RawPrediction
from embriai.core.ports.explainability_port import ExplainabilityPort
from embriai.core.ports.hmis_sync_port import HMISSyncPort
from embriai.core.ports.model_registry_port import ModelRegistryPort
from embriai.core.ports.pdf_port import PDFGenerationPort
from embriai.core.ports.storage_port import StoragePort

__all__ = [
    "ClassifierPort",
    "RawPrediction",
    "ExplainabilityPort",
    "HMISSyncPort",
    "ModelRegistryPort",
    "PDFGenerationPort",
    "StoragePort",
]
