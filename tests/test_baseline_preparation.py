import numpy as np

from src.training.baseline_preparation import direction_majority_baseline, evaluate_persistence, volatility_mean_baseline
from src.training.paired_dataset import build_paired_dataset
from tests.test_paired_dataset import market_frame


def test_baselines_use_training_labels_and_validation_prices():
    result = build_paired_dataset(market_frame(), "BTC", "ETH", horizon=1, sequence_length=12, correlation_window=12)
    train = result["splits"]["train"]
    validation = result["splits"]["validation"]
    persistence = evaluate_persistence(validation)
    assert np.isclose(persistence["return_mae"], np.mean(np.abs(validation.returns)))
    assert np.isclose(persistence["price_mae"], np.mean(np.abs(validation.price - validation.current_price)))
    assert persistence["direction_accuracy"] is None
    assert direction_majority_baseline(train, validation)["predicted_direction"] == int(np.mean(train.direction) > 0.5)
    assert volatility_mean_baseline(train, validation)["predicted_volatility"] == np.mean(train.volatility)
