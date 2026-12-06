from __future__ import annotations

from typing import Dict, Iterable

import numpy as np

from src.analysis.baselines import regression_metrics
from src.training.experiment_runner import ExperimentRunner


def run_ablation_suite(dataset: Dict[str, np.ndarray], input_dim: int, epochs: int = 5) -> Dict[str, object]:
    """Compare the implemented neural variants on one fixed chronological split."""
    runner = ExperimentRunner()
    results = {
        "single_task_lstm": runner.run_single_task_price_experiment(dataset, input_dim, epochs=epochs),
        "multitask_lstm": runner.run_multitask_experiment(dataset, input_dim, epochs=epochs),
        "relational_attention": runner.run_relational_experiment(dataset, input_dim, epochs=epochs),
    }
    return results


def walk_forward_evaluate(
    values: np.ndarray,
    window: int = 100,
    horizon: int = 1,
) -> Dict[str, object]:
    """Evaluate a leakage-safe persistence forecast over rolling origins."""
    values = np.asarray(values, dtype=float)
    if window < 2 or horizon < 1 or len(values) <= window + horizon:
        raise ValueError("Not enough values for the requested walk-forward window and horizon.")
    actual = []
    predicted = []
    for origin in range(window, len(values) - horizon + 1):
        actual.append(values[origin + horizon - 1])
        predicted.append(values[origin - 1])
    return {
        "model": "walk_forward_persistence",
        "window": window,
        "horizon": horizon,
        "metrics": regression_metrics(np.asarray(actual), np.asarray(predicted)),
        "observations": len(actual),
    }
