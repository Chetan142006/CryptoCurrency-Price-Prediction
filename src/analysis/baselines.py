from __future__ import annotations

from typing import Dict

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "r2": float(r2_score(y_true, y_pred)) if len(np.unique(y_true)) > 1 else 0.0,
    }


def persistence_baseline(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    return np.roll(values, 1)


def moving_average_baseline(values: np.ndarray, window: int = 12) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    prediction = np.empty_like(values)
    for index in range(len(values)):
        prediction[index] = values[max(0, index - window):index].mean() if index else values[0]
    return prediction


def gradient_boosting_baseline(features: np.ndarray, target: np.ndarray, train_ratio: float = 0.7) -> Dict[str, object]:
    """Non-neural benchmark using flattened sequence features."""
    x = np.asarray(features, dtype=float).reshape(len(features), -1)
    split = int(len(x) * train_ratio)
    model = HistGradientBoostingRegressor(random_state=42)
    model.fit(x[:split], target[:split])
    prediction = model.predict(x[split:])
    return {"model": "hist_gradient_boosting", "metrics": regression_metrics(target[split:], prediction), "predictions": prediction}
