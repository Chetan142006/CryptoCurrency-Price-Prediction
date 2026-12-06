import numpy as np

from src.training.experiment_runner import ExperimentRunner


def test_experiment_runner_runs_single_task_and_multitask_reports():
    dataset = {
        "X": np.random.randn(60, 5, 2).astype(np.float32),
        "y_price": np.random.randn(60).astype(np.float32),
        "y_direction": np.random.randint(0, 2, size=60).astype(np.float32),
        "y_volatility": np.random.randn(60).astype(np.float32),
    }

    runner = ExperimentRunner()
    single_task = runner.run_single_task_price_experiment(dataset, input_dim=2, hidden_dim=8, epochs=2, lr=1e-3)
    multitask = runner.run_multitask_experiment(dataset, input_dim=2, hidden_dim=8, epochs=2, lr=1e-3)

    assert "model" in single_task
    assert "metrics" in single_task
    assert "test_metrics" in single_task
    assert single_task["metrics"]["mae"] >= 0
    assert multitask["model"] == "multitask"
    assert "price" in multitask["metrics"]
    assert "direction" in multitask["metrics"]
    assert "test_metrics" in multitask
