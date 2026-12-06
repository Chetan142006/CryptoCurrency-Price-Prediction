from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.training.experiment_runner import ExperimentRunner
from src.training.configuration import load_config, set_reproducible_seed
from src.training.experiment_tracker import ExperimentTracker


def generate_synthetic_dataset(n_samples: int = 200, seq_len: int = 12, feature_dim: int = 3) -> Dict[str, np.ndarray]:
    rng = np.random.default_rng(42)
    x = rng.normal(0.0, 1.0, size=(n_samples, seq_len, feature_dim)).astype(np.float32)

    trend = np.linspace(0.0, 1.0, n_samples, dtype=np.float32)[:, None]
    signal = x[:, :, 0] * 0.5 + trend * 2.0
    y_price = signal[:, -1] + rng.normal(0.0, 0.05, size=n_samples).astype(np.float32)
    y_direction = (y_price > np.median(y_price)).astype(np.float32)
    y_volatility = np.abs(rng.normal(0.0, 0.2, size=n_samples)).astype(np.float32)

    dataset = {
        "X": x,
        "y_price": y_price,
        "y_direction": y_direction,
        "y_volatility": y_volatility,
    }
    return dataset


def build_experiment_report(dataset: Dict[str, np.ndarray], input_dim: int = 3, hidden_dim: int = 16, epochs: int = 2, lr: float = 1e-3, target_key: str = "y_price"):
    runner = ExperimentRunner(checkpoint_dir="results/checkpoints")
    single_task = runner.run_single_task_price_experiment(dataset, input_dim=input_dim, hidden_dim=hidden_dim, epochs=epochs, lr=lr, target_key=target_key)
    multitask = runner.run_multitask_experiment(dataset, input_dim=input_dim, hidden_dim=hidden_dim, epochs=epochs, lr=lr, target_key=target_key)
    relational_multitask = runner.run_relational_experiment(dataset, input_dim=input_dim, hidden_dim=hidden_dim, epochs=epochs, lr=lr, target_key=target_key)

    metric_key = "price" if target_key == "y_price" else "return"

    summary = {
        f"single_task_{metric_key}_mae": single_task["metrics"]["mae"],
        f"single_task_{metric_key}_rmse": single_task["metrics"]["rmse"],
        f"multitask_{metric_key}_mae": multitask["metrics"][metric_key]["mae"],
        "multitask_direction_accuracy": multitask["metrics"]["direction"]["accuracy"],
        f"relational_multitask_{metric_key}_mae": relational_multitask["metrics"][metric_key]["mae"],
        "relational_multitask_direction_accuracy": relational_multitask["metrics"]["direction"]["accuracy"],
        f"single_task_test_{metric_key}_mae": single_task["test_metrics"]["mae"],
        f"multitask_test_{metric_key}_mae": multitask["test_metrics"][metric_key]["mae"],
        "multitask_test_direction_accuracy": multitask["test_metrics"]["direction"]["accuracy"],
        f"relational_multitask_test_{metric_key}_mae": relational_multitask["test_metrics"][metric_key]["mae"],
        "relational_multitask_test_direction_accuracy": relational_multitask["test_metrics"]["direction"]["accuracy"],
    }

    return {
        "single_task_price": single_task,
        "multitask": multitask,
        "relational_multitask": relational_multitask,
        "summary": summary,
    }


def main():
    parser = argparse.ArgumentParser(description="Run the baseline, multitask, and relational experiment comparison.")
    parser.add_argument("--samples", type=int, default=200, help="Synthetic dataset sample count.")
    parser.add_argument("--seq-len", type=int, default=12, help="Sequence length for each example.")
    parser.add_argument("--feature-dim", type=int, default=3, help="Feature dimension per time step.")
    parser.add_argument("--epochs", type=int, default=2, help="Training epochs for each model.")
    parser.add_argument("--lr", type=float, default=1e-3, help="Learning rate.")
    parser.add_argument("--hidden-dim", type=int, default=16, help="Hidden dimension for the LSTM models.")
    parser.add_argument("--config", default="configs/baseline.yaml", help="YAML configuration file.")
    parser.add_argument("--seed", type=int, default=None, help="Override the configured random seed.")
    parser.add_argument("--output-dir", default="results", help="Directory for experiment logs.")
    args = parser.parse_args()

    config = load_config(args.config)
    seed = args.seed if args.seed is not None else int(config.get("training", {}).get("seed", 42))
    set_reproducible_seed(seed)

    training = config.get("training", {})
    args.epochs = args.epochs if args.epochs != 2 else int(training.get("epochs", args.epochs))
    args.lr = args.lr if args.lr != 1e-3 else float(training.get("learning_rate", args.lr))
    model_config = config.get("model", {})
    args.seq_len = args.seq_len if args.seq_len != 12 else int(model_config.get("sequence_length", args.seq_len))
    args.hidden_dim = args.hidden_dim if args.hidden_dim != 16 else int(model_config.get("hidden_dim", args.hidden_dim))

    dataset = generate_synthetic_dataset(
        n_samples=args.samples,
        seq_len=args.seq_len,
        feature_dim=args.feature_dim,
    )
    report = build_experiment_report(
        dataset,
        input_dim=args.feature_dim,
        hidden_dim=args.hidden_dim,
        epochs=args.epochs,
        lr=args.lr,
    )

    report["metadata"] = {"seed": seed, "config": str(args.config)}
    tracker = ExperimentTracker(Path(args.output_dir) / "logs")
    log_path = tracker.log("synthetic_experiment", report)
    print(json.dumps(report["summary"] | {"log_path": str(log_path)}, indent=2))


if __name__ == "__main__":
    main()
