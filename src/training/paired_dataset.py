"""Build comparable single-coin and pair datasets without future leakage."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.features.pairwise import pairwise_features
from src.features.targets import TargetBuilder
from src.features.technical_indicators import FeatureEngineer


@dataclass
class DatasetSplit:
    """Arrays for samples in one chronological partition."""

    single: np.ndarray
    pair: np.ndarray
    relationship: np.ndarray
    current_price: np.ndarray
    price: np.ndarray
    returns: np.ndarray
    direction: np.ndarray
    volatility: np.ndarray
    timestamps: np.ndarray
    target_timestamps: np.ndarray


def build_paired_dataset(frame: pd.DataFrame, target_symbol: str, partner_symbol: str,
                         horizon: int = 1, sequence_length: int = 48,
                         correlation_window: int = 48) -> dict:
    """Create aligned partitions and scalers fitted only on training observations.

    Partition boundaries apply to both origin and label times. Windows may use
    earlier history, but labels crossing a boundary are omitted.
    """
    if target_symbol == partner_symbol:
        raise ValueError("Target and partner must be different assets.")
    if horizon not in (1, 4) or sequence_length < 1 or correlation_window < 2:
        raise ValueError("Use horizon 1 or 4, a positive sequence length, and a correlation window of at least 2.")
    data = frame[frame.symbol.isin([target_symbol, partner_symbol])].copy()
    if "is_closed" in data and not data["is_closed"].eq(True).all():
        raise ValueError("Forming candles cannot be used in a training dataset.")
    data["open_time"] = pd.to_datetime(data["open_time"], utc=True)
    if set(data.symbol.unique()) != {target_symbol, partner_symbol}:
        raise ValueError("Both selected assets require candle data.")
    data = FeatureEngineer().build_features(data)
    target_data = TargetBuilder.build_targets(data, horizon=horizon)
    target = target_data[target_data.symbol == target_symbol].set_index("open_time")
    partner = target_data[target_data.symbol == partner_symbol].set_index("open_time")
    if not target.index.equals(partner.index):
        raise ValueError("Target and partner timestamps must match exactly.")
    columns = ["returns", "sma_14", "ema_12", "rsi_14", "rolling_volatility", "volume_change", "volume_sma_14", "atr_14"]
    pair_data = pairwise_features(target["returns"], partner["returns"], correlation_window)
    coin_values = np.stack([target[columns].to_numpy(float), partner[columns].to_numpy(float)], axis=1)
    relationships = pair_data.to_numpy(float)
    times = target.index
    train_end, validation_end = int(len(times) * .7), int(len(times) * .85)
    indices = {"train": [], "validation": [], "test": []}
    for end in range(sequence_length - 1, len(times) - horizon):
        start = end - sequence_length + 1
        if not np.isfinite(coin_values[start:end + 1]).all() or not np.isfinite(relationships[end]).all():
            continue
        if end + horizon < train_end:
            partition = "train"
        elif end >= train_end and end + horizon < validation_end:
            partition = "validation"
        elif end >= validation_end:
            partition = "test"
        else:
            continue
        indices[partition].append(end)
    if any(not values for values in indices.values()):
        raise ValueError("Not enough valid samples for all chronological partitions.")
    # Only rows appearing in training input windows may influence the scaler.
    training_rows = np.unique(np.concatenate([np.arange(end - sequence_length + 1, end + 1) for end in indices["train"]]))
    mean = coin_values[training_rows].mean(axis=0)
    scale = coin_values[training_rows].std(axis=0)
    scale[scale < 1e-8] = 1.0
    relationship_mean = relationships[indices["train"]].mean(axis=0)
    relationship_scale = relationships[indices["train"]].std(axis=0)
    relationship_scale[relationship_scale < 1e-8] = 1.0
    scaled = (coin_values - mean) / scale
    result = {}
    for name, ends in indices.items():
        pair = np.stack([scaled[end - sequence_length + 1:end + 1].transpose(1, 0, 2) for end in ends]).astype(np.float32)
        result[name] = DatasetSplit(
            single=pair[:, 0], pair=pair,
            relationship=((relationships[ends] - relationship_mean) / relationship_scale).astype(np.float32),
            current_price=target.close.iloc[ends].to_numpy(float),
            price=target.future_close.iloc[ends].to_numpy(float),
            returns=target.future_return.iloc[ends].to_numpy(float),
            direction=target.direction.iloc[ends].to_numpy(int),
            volatility=target.volatility.iloc[ends].to_numpy(float),
            timestamps=times[ends].to_numpy(), target_timestamps=times[np.array(ends) + horizon].to_numpy(),
        )
    return {"splits": result, "feature_names": columns, "relationship_names": list(pair_data.columns),
            "target_symbol": target_symbol, "partner_symbol": partner_symbol, "horizon": horizon,
            "sequence_length": sequence_length, "correlation_window": correlation_window,
            "scaler": {"mean": mean.tolist(), "scale": scale.tolist(), "relationship_mean": relationship_mean.tolist(), "relationship_scale": relationship_scale.tolist()},
            "boundaries": {"train_end": times[train_end].isoformat(), "validation_end": times[validation_end].isoformat()}}
