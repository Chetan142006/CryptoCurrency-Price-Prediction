import numpy as np

from src.training.paired_dataset import build_paired_dataset
from src.training.robust_evaluation import evaluate, train_and_evaluate
from tests.test_paired_dataset import market_frame


def test_walk_forward_metrics_and_label_boundary():
    dataset = build_paired_dataset(market_frame(), "BTC", "ETH", 4, 12, 12)
    train, validation = dataset["splits"]["train"], dataset["splits"]["validation"]
    assert train.target_timestamps.max() < validation.timestamps.min()
    baseline = evaluate(validation, np.zeros(len(validation.returns)), np.zeros(len(validation.returns)), np.zeros(len(validation.returns)))
    assert np.isclose(baseline["return"]["mae"], np.mean(np.abs(validation.returns)))
    result = train_and_evaluate(train, validation, "pair_with_relationship", epochs=1)
    assert 0 <= result["direction"]["accuracy"] <= 1
    assert result["volatility"]["mae"] >= 0
