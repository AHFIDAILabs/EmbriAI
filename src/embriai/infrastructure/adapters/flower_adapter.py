"""FlowerAdapter — federated learning client/server wrapper using Flower
(flwr).

See SYSTEM_DESIGN.md D8 (federated learning, no raw data leaves a
facility) and section 5.2 (federated training rounds across the 8 FCT
facilities).

This is intentionally NOT exposed as a core/ports/ interface — federated
training is an offline, scheduled, multi-facility orchestration process
(see scripts/run_federated_round.py), not something invoked synchronously
from the request path the way ClassifierPort or StoragePort are. It
lives in infrastructure/adapters/ because it is still infrastructure
(wraps the flwr library), but is driven by scripts/, not by api/.
"""

from __future__ import annotations

try:
    import flwr as fl
except ImportError:  # pragma: no cover
    fl = None  # type: ignore[assignment]


class EmbriAIFlowerClient:  # TODO(Phase 3): inherit fl.client.NumPyClient once flwr is installed
    """Per-facility Flower client. Runs at each of the 8 FCT validation
    facilities during a federated training round.

    TODO(Phase 3): XGBoost is not a neural network, so this must use
    Flower's `flwr.server.strategy` extensions for tree-based federated
    learning (e.g. federated boosting via histogram aggregation) rather
    than the standard NumPyClient gradient-averaging pattern most Flower
    examples assume. This is flagged explicitly because it is the
    single biggest technical risk in the Phase 3/4 federated learning
    deliverable — confirm Flower's tree-based FL support is mature
    enough before Phase 3 begins, or budget time for a custom
    aggregation strategy.
    """

    def __init__(self, local_training_data_path: str) -> None:
        if fl is None:
            raise ImportError(
                "flwr must be installed to use EmbriAIFlowerClient. "
                "Install with: pip install embriai[fl]"
            )
        self._local_training_data_path = local_training_data_path

    def fit(self, parameters, config):  # type: ignore[no-untyped-def]
        """TODO(Phase 3-4): implement local training round, returning
        updated model weights/histograms — never raw patient records.
        """
        raise NotImplementedError("TODO(Phase 3-4): implement local FL training round.")

    def evaluate(self, parameters, config):  # type: ignore[no-untyped-def]
        """TODO(Phase 3-4): implement local evaluation of the global
        model against this facility's held-out validation slice.
        """
        raise NotImplementedError("TODO(Phase 3-4): implement local FL evaluation.")


class FlowerServerCoordinator:
    """Coordinates a federated training round across all 8 FCT
    facilities. Invoked by scripts/run_federated_round.py, not by the
    API layer.
    """

    def __init__(self, num_rounds: int, min_facilities: int = 8) -> None:
        self._num_rounds = num_rounds
        self._min_facilities = min_facilities

    def run(self) -> None:
        """TODO(Phase 4): implement fl.server.start_server() with an
        appropriate strategy (see EmbriAIFlowerClient docstring re:
        tree-based FL). Aggregated model is pushed to the MLflow
        registry (infrastructure/adapters/mlflow_adapter.py) at the end
        of each round.
        """
        raise NotImplementedError("TODO(Phase 4): implement federated round orchestration.")
