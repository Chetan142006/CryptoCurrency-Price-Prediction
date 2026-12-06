"""Prepare transparent baseline forecasts and validation metrics.

These functions do not train a model. They establish a reference that later
trained models must improve on using the same validation observations.
"""

import numpy as np
from sklearn.metrics import balanced_accuracy_score, mean_absolute_error, mean_squared_error

from src.training.paired_dataset import DatasetSplit


def persistence_forecast(split: DatasetSplit) -> dict[str, np.ndarray]:
    """Predict no change in price and report no directional opinion."""
    return {"price": split.current_price.copy(), "returns": np.zeros(len(split.current_price))}


def evaluate_persistence(split: DatasetSplit) -> dict[str, float | None]:
    """Measure price and return errors; direction is not defined at zero return."""
    forecast = persistence_forecast(split)
    return {
        "price_mae": float(mean_absolute_error(split.price, forecast["price"])),
        "price_rmse": float(np.sqrt(mean_squared_error(split.price, forecast["price"]))),
        "return_mae": float(mean_absolute_error(split.returns, forecast["returns"])),
        "return_rmse": float(np.sqrt(mean_squared_error(split.returns, forecast["returns"]))),
        "direction_accuracy": None,
        "volatility_mae": None,
    }


def direction_majority_baseline(train: DatasetSplit, validation: DatasetSplit) -> dict[str, float | int]:
    """Choose the majority direction from training labels only."""
    direction = int(np.mean(train.direction) > 0.5)
    predictions = np.full(len(validation.direction), direction)
    return {
        "predicted_direction": direction,
        "accuracy": float(np.mean(predictions == validation.direction)),
        "balanced_accuracy": float(balanced_accuracy_score(validation.direction, predictions)),
    }


def volatility_mean_baseline(train: DatasetSplit, validation: DatasetSplit) -> dict[str, float]:
    """Forecast training-period mean future volatility for each validation sample."""
    predicted = float(np.mean(train.volatility))
    return {"predicted_volatility": predicted,
            "mae": float(mean_absolute_error(validation.volatility, np.full(len(validation.volatility), predicted)))}
