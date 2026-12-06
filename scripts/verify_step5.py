"""Read-only verification of hourly features and targets against stored candles."""

import numpy as np
import pandas as pd
from sqlalchemy import text

from backend.app.core.settings import Settings
from backend.app.db.session import create_database_engine
from src.features.pairwise import pairwise_features
from src.features.targets import TargetBuilder
from src.features.technical_indicators import FeatureEngineer
from src.training.run_real_experiment import build_aligned_dataset


def main() -> None:
    engine = create_database_engine(Settings.from_environment().database_url)
    query = text("""
        SELECT a.symbol, c.open_time, c.open, c.high, c.low, c.close, c.volume
        FROM market_candles c JOIN assets a ON a.id = c.asset_id
        WHERE c.interval = '1h' AND c.is_closed = true
          AND a.symbol IN ('BTCUSDT', 'ETHUSDT', 'BNBUSDT')
        ORDER BY a.symbol, c.open_time
    """)
    with engine.connect() as connection:
        frame = pd.read_sql(query, connection)
    symbols = ["BTCUSDT", "ETHUSDT", "BNBUSDT"]
    if set(frame.symbol.unique()) != set(symbols):
        raise ValueError("Database must contain all three supported assets.")
    frame["open_time"] = pd.to_datetime(frame.open_time, utc=True)
    features = FeatureEngineer().build_features(frame)
    for symbol, group in features.groupby("symbol"):
        if (group.open_time.diff().dropna() != pd.Timedelta(hours=1)).any():
            raise ValueError(f"{symbol} contains missing or duplicate hours.")
        print(f"{symbol}: {len(group)} closed hourly candles, no gaps")
        for horizon in (1, 4):
            target = TargetBuilder.build_targets(group, horizon=horizon)
            expected = group.close.shift(-horizon)
            if not np.allclose(target.future_close, expected, equal_nan=True):
                raise AssertionError(f"{symbol}: target close misaligned for {horizon}h")
            actual_volatility = np.sqrt(sum(np.log(group.close.shift(-step) / group.close.shift(-(step - 1))) ** 2 for step in range(1, horizon + 1)))
            if not np.allclose(target.volatility, actual_volatility, equal_nan=True):
                raise AssertionError(f"{symbol}: volatility misaligned for {horizon}h")
            print(f"  {horizon}h price and volatility targets verified")
    returns = features.pivot(index="open_time", columns="symbol", values="returns")
    for first, second in (("BTCUSDT", "ETHUSDT"), ("BTCUSDT", "BNBUSDT"), ("ETHUSDT", "BNBUSDT")):
        pair = pairwise_features(returns[first], returns[second])
        expected = returns[first].rolling(48).corr(returns[second])
        if not np.allclose(pair.rolling_correlation, expected, equal_nan=True):
            raise AssertionError(f"Correlation mismatch for {first}/{second}")
        print(f"{first}/{second}: rolling correlation verified")
    for horizon in (1, 4):
        recent = features.groupby("symbol", group_keys=False).tail(200)
        sample = build_aligned_dataset(recent, symbols, ["close", "returns", "sma_14", "ema_12", "rsi_14"], 48, horizon, 48)
        if not np.isfinite(sample["y_volatility"]).all():
            raise AssertionError("Experiment dataset contains invalid volatility targets.")
        print(f"Legacy aligned dataset: {horizon}h target integration verified ({len(sample['X'])} samples)")


if __name__ == "__main__":
    main()
