from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd


class RollingCorrelationEngine:
    """Compute rolling correlation matrices for a set of symbols over time."""

    def __init__(self, window: int = 30):
        if window < 2:
            raise ValueError("window must be at least 2.")
        self.window = window

    def compute(self, df: pd.DataFrame) -> np.ndarray:
        if df.empty:
            return np.empty((0, 0, 0), dtype=float)

        if "returns" not in df.columns:
            raise ValueError("RollingCorrelationEngine requires a 'returns' column.")
        returns = df.pivot(index="open_time", columns="symbol", values="returns").sort_index().sort_index(axis=1)
        matrix = np.zeros((len(returns), len(returns.columns), len(returns.columns)), dtype=float)
        for i, symbol in enumerate(returns.columns):
            for j, other in enumerate(returns.columns):
                correlation = returns[symbol].rolling(self.window, min_periods=2).corr(returns[other])
                matrix[:, i, j] = correlation.replace([np.inf, -np.inf], np.nan).fillna(0).to_numpy()
        return matrix
