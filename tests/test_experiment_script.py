import numpy as np

from src.training.run_experiment import build_experiment_report


def test_build_experiment_report_returns_required_sections():
    dataset = {
        "X": np.random.randn(40, 5, 3).astype(np.float32),
        "y_price": np.random.randn(40).astype(np.float32),
        "y_direction": np.random.randint(0, 2, size=40).astype(np.float32),
        "y_volatility": np.random.randn(40).astype(np.float32),
    }

    report = build_experiment_report(dataset)

    assert "single_task_price" in report
    assert "multitask" in report
    assert "relational_multitask" in report
    assert "summary" in report
    assert isinstance(report["summary"], dict)
