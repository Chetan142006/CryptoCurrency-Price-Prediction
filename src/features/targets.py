from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd


class TargetBuilder:
    """Construct causal forecasting targets from a market feature frame."""

    @staticmethod
    def build_targets(df: pd.DataFrame, horizon: int = 1, direction_threshold: float = 0.0) -> pd.DataFrame:
        if df.empty:
            return df.copy()

        if horizon < 1:
            raise ValueError("horizon must be at least 1.")

        data = df.copy().sort_values(["symbol", "open_time"]).reset_index(drop=True)

        times = pd.to_datetime(data["open_time"], utc=True, errors="raise")
        differences = times.groupby(data["symbol"]).diff().dropna()
        if (differences != pd.Timedelta(hours=1)).any():
            raise ValueError("Target generation requires consecutive, unique hourly candles for each symbol.")

        if "close" not in data.columns:
            raise ValueError("TargetBuilder requires a 'close' column.")

        data["future_close"] = data.groupby("symbol")["close"].shift(-horizon)
        future_relative = data.groupby("symbol")["close"].transform(lambda s: s.shift(-horizon))
        data["future_return"] = (future_relative / data["close"]) - 1.0
        data["direction"] = (data["future_return"] > direction_threshold).where(data["future_return"].notna()).astype("Int64")

        # Root-sum-of-squared future log returns remains meaningful for H=1.
        def future_realized_volatility(close: pd.Series) -> pd.Series:
            log_return = np.log(close / close.shift(1))
            future_squared = pd.concat([log_return.shift(-step) ** 2 for step in range(1, horizon + 1)], axis=1)
            return np.sqrt(future_squared.sum(axis=1, min_count=horizon))

        data["volatility"] = data.groupby("symbol")["close"].transform(future_realized_volatility)

        return data


class SequenceBuilder:
    """Create supervised examples using chronological sliding windows."""

    @staticmethod
    def build_sequences(
        df: pd.DataFrame,
        sequence_length: int = 60,
        horizon: int = 1,
        feature_columns: List[str] | None = None,
    ) -> List[Dict[str, np.ndarray]]:
        if df.empty:
            return []

        data = df.copy().sort_values(["symbol", "open_time"]).reset_index(drop=True)
        if sequence_length < 1 or horizon < 1:
            raise ValueError("sequence_length and horizon must be positive.")
        differences = pd.to_datetime(data["open_time"], utc=True).groupby(data["symbol"]).diff().dropna()
        if (differences != pd.Timedelta(hours=1)).any():
            raise ValueError("Sequences require consecutive, unique hourly candles for each symbol.")
        if feature_columns is None:
            feature_columns = ["close", "returns", "sma_14", "rsi_14"]

        samples: List[Dict[str, np.ndarray]] = []

        for symbol, group in data.groupby("symbol"):
            group = group.reset_index(drop=True)
            for idx in range(len(group) - sequence_length - horizon + 1):
                window = group.iloc[idx : idx + sequence_length]
                target_row = group.iloc[idx + sequence_length - 1]

                X = window[feature_columns].to_numpy(dtype=float)
                y_price = float(target_row["future_close"]) if "future_close" in target_row.index else float(window["close"].iloc[-1])
                y_direction = int(target_row["direction"]) if "direction" in target_row.index else 0
                y_volatility = float(target_row["volatility"]) if "volatility" in target_row.index else 0.0

                samples.append({
                    "symbol": symbol,
                    "X": X,
                    "y_price": np.array(y_price, dtype=float),
                    "y_direction": np.array(y_direction, dtype=int),
                    "y_volatility": np.array(y_volatility, dtype=float),
                })

        return samples
