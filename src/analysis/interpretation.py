from __future__ import annotations

from typing import Dict

import numpy as np
import torch


def summarize_attention(attention: torch.Tensor, symbols: list[str] | None = None) -> Dict[str, object]:
    weights = attention.detach().cpu().numpy()
    mean_weights = weights.mean(axis=(0, 1)) if weights.ndim == 3 else weights.mean(axis=0)
    labels = symbols or [str(index) for index in range(len(mean_weights))]
    ranking = sorted(zip(labels, mean_weights.tolist()), key=lambda item: item[1], reverse=True)
    return {"mean_weights": dict(ranking), "top_influences": ranking}


def permutation_importance(model, x: np.ndarray, y: np.ndarray, metric_fn, seed: int = 42) -> Dict[int, float]:
    """Estimate feature importance by shuffling each feature in-place."""
    rng = np.random.default_rng(seed)
    baseline = float(metric_fn(y, model(x)))
    importance = {}
    for feature in range(x.shape[-1]):
        shuffled = x.copy()
        shuffled[..., feature] = rng.permutation(shuffled[..., feature].reshape(-1)).reshape(shuffled[..., feature].shape)
        importance[feature] = float(metric_fn(y, model(shuffled)) - baseline)
    return importance
