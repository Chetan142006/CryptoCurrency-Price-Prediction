import numpy as np

from src.training.evaluation import compute_classification_metrics, compute_regression_metrics, chronological_split


def test_regression_metrics_are_reasonable():
    y_true = np.array([1.0, 2.0, 3.0])
    y_pred = np.array([1.0, 2.0, 4.0])

    metrics = compute_regression_metrics(y_true, y_pred)

    assert metrics["mae"] > 0
    assert metrics["rmse"] > 0
    assert metrics["r2"] >= -1.0


def test_classification_metrics_are_close_to_expected():
    y_true = np.array([0, 1, 1, 0])
    y_pred = np.array([0, 1, 0, 0])

    metrics = compute_classification_metrics(y_true, y_pred)

    assert metrics["accuracy"] == 0.75
    assert metrics["precision"] == 1.0
    assert metrics["recall"] == 0.5
    assert metrics["f1"] == 0.6666666666666666


def test_chronological_split_keeps_order_and_respects_ratios():
    values = np.arange(20)
    train, val, test = chronological_split(values, train_ratio=0.7, val_ratio=0.15, test_ratio=0.15)

    assert list(train) == list(range(0, 14))
    assert list(val) == list(range(14, 17))
    assert list(test) == list(range(17, 20))
