from __future__ import annotations

from typing import Dict, Tuple

import numpy as np
import pandas as pd


def preprocess_market_frame(
    df: pd.DataFrame,
    interval: str = "1h",
    clip_quantile: Tuple[float, float] = (0.001, 0.999),
) -> tuple[pd.DataFrame, Dict[str, object]]:
    """Normalize timestamps, remove invalid candles, fill missing intervals, and report quality."""
    if df.empty:
        return df.copy(), {"rows_before": 0, "rows_after": 0, "missing_candles": 0, "outliers_clipped": 0}
    data = df.copy()
    data["open_time"] = pd.to_datetime(data["open_time"], utc=True, errors="coerce")
    data = data.dropna(subset=["open_time", "close"]).drop_duplicates(["symbol", "open_time"])
    data = data.sort_values(["symbol", "open_time"]).reset_index(drop=True)
    before = len(data)
    valid = (data["high"] >= data[["open", "close"]].max(axis=1)) & (data["low"] <= data[["open", "close"]].min(axis=1))
    data = data.loc[valid & (data["close"] > 0) & (data["volume"] >= 0)].copy()
    outliers = 0
    for symbol, indices in data.groupby("symbol").groups.items():
        returns = data.loc[indices, "close"].pct_change()
        low, high = returns.quantile(clip_quantile).tolist()
        mask = returns.clip(low, high) != returns
        outliers += int(mask.fillna(False).sum())
        data.loc[indices, "close"] = data.loc[indices, "close"].iloc[0] * (1 + returns.clip(low, high).fillna(0)).cumprod()
    missing = 0
    freq = pd.tseries.frequencies.to_offset(interval).freqstr
    frames = []
    for symbol, group in data.groupby("symbol"):
        indexed = group.set_index("open_time").sort_index()
        full_index = pd.date_range(indexed.index.min(), indexed.index.max(), freq=freq, tz="UTC")
        missing += len(full_index.difference(indexed.index))
        indexed = indexed.reindex(full_index)
        indexed["symbol"] = symbol
        indexed["close"] = indexed["close"].ffill()
        for column in ["open", "high", "low"]:
            indexed[column] = indexed[column].fillna(indexed["close"])
        indexed["volume"] = indexed["volume"].fillna(0.0)
        indexed.index.name = "open_time"
        frames.append(indexed.reset_index())
    result = pd.concat(frames, ignore_index=True).sort_values(["symbol", "open_time"]).reset_index(drop=True)
    return result, {"rows_before": before, "rows_after": len(result), "missing_candles": missing, "outliers_clipped": outliers}
