from __future__ import annotations

import numpy as np
import pandas as pd

from src.features.targets import SequenceBuilder, TargetBuilder


class DatasetBuilder:
    """Build per-symbol sequences with targets aligned to the last input candle."""

    def __init__(self, sequence_length: int = 60, horizon: int = 1):
        self.sequence_length = sequence_length
        self.horizon = horizon

    def build_dataset(self, df: pd.DataFrame, feature_columns: list[str]) -> dict[str, np.ndarray]:
        targets = TargetBuilder.build_targets(df, horizon=self.horizon)
        samples = SequenceBuilder.build_sequences(targets, self.sequence_length, self.horizon, feature_columns)
        return {
            "X": np.stack([sample["X"] for sample in samples]) if samples else np.array([], dtype=float),
            "y_price": np.asarray([sample["y_price"] for sample in samples], dtype=float),
            "y_direction": np.asarray([sample["y_direction"] for sample in samples], dtype=float),
            "y_volatility": np.asarray([sample["y_volatility"] for sample in samples], dtype=float),
        }
