import pandas as pd

from src.features.technical_indicators import FeatureEngineer, compute_rsi


def test_compute_rsi_returns_valid_range_and_no_nan_for_full_window():
    prices = pd.Series([100, 101, 102, 103, 104, 103, 102, 101, 100, 99, 98, 97, 96, 95, 94, 93, 92, 91, 90, 89])

    rsi = compute_rsi(prices, window=14)

    assert rsi.notna().all()
    assert ((rsi >= 0) & (rsi <= 100)).all()


def test_feature_engineer_builds_technical_features_and_returns_dataframe():
    df = pd.DataFrame(
        {
            "symbol": ["BTCUSDT"] * 30,
            "open_time": pd.date_range("2024-01-01", periods=30, freq="h"),
            "open": [100 + i for i in range(30)],
            "high": [101 + i for i in range(30)],
            "low": [99 + i for i in range(30)],
            "close": [100 + i for i in range(30)],
            "volume": [50 + i for i in range(30)],
        }
    )

    engineered = FeatureEngineer().build_features(df)

    assert isinstance(engineered, pd.DataFrame)
    assert {"returns", "rsi_14", "sma_14", "ema_12", "ema_26"}.issubset(engineered.columns)
    assert engineered["returns"].notna().all()
    assert engineered["rsi_14"].notna().any()
