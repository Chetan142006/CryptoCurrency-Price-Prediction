from __future__ import annotations

import pandas as pd


def compute_rsi(series: pd.Series, window: int = 14) -> pd.Series:
    """Compute the Relative Strength Index (RSI) using Wilder's smoothing."""
    delta = series.diff()
    gain = delta.clip(lower=0).fillna(0)
    loss = (-delta).clip(lower=0).fillna(0)

    avg_gain = gain.ewm(alpha=1 / window, min_periods=window, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / window, min_periods=window, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, pd.NA)
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(50.0)


class FeatureEngineer:
    """Create technical features required for forecasting models."""

    def build_features(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df.copy()

        data = df.copy().sort_values(["symbol", "open_time"]).reset_index(drop=True)

        data["returns"] = data.groupby("symbol")["close"].pct_change().fillna(0.0)
        data["sma_14"] = data.groupby("symbol")["close"].transform(lambda s: s.rolling(14, min_periods=1).mean())
        data["ema_12"] = data.groupby("symbol")["close"].transform(lambda s: s.ewm(span=12, adjust=False).mean())
        data["ema_26"] = data.groupby("symbol")["close"].transform(lambda s: s.ewm(span=26, adjust=False).mean())
        data["rsi_14"] = data.groupby("symbol")["close"].transform(lambda s: compute_rsi(s, window=14))

        data["rolling_volatility"] = data.groupby("symbol")["returns"].transform(lambda s: s.rolling(14, min_periods=14).std())
        if "volume" in data:
            data["volume_change"] = data.groupby("symbol")["volume"].pct_change(fill_method=None).replace([float("inf"), float("-inf")], float("nan"))
            data["volume_sma_14"] = data.groupby("symbol")["volume"].transform(lambda s: s.rolling(14, min_periods=14).mean())
        if {"high", "low"}.issubset(data.columns):
            previous_close = data.groupby("symbol")["close"].shift(1)
            true_range = pd.concat([data["high"] - data["low"], (data["high"] - previous_close).abs(), (data["low"] - previous_close).abs()], axis=1).max(axis=1)
            data["atr_14"] = true_range.groupby(data["symbol"]).transform(lambda s: s.rolling(14, min_periods=14).mean())

        return data
