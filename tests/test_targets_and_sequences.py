import pandas as pd
import pytest

from src.features.targets import SequenceBuilder, TargetBuilder


def test_missing_hour_is_rejected_instead_of_shortening_forecast_horizon():
    frame = pd.DataFrame({"symbol": ["BTC"] * 3, "open_time": pd.to_datetime(["2024-01-01 00:00", "2024-01-01 01:00", "2024-01-01 03:00"]), "close": [100., 101., 102.]})
    with pytest.raises(ValueError, match="consecutive"):
        TargetBuilder.build_targets(frame)


def test_target_builder_creates_direction_and_volatility_targets_without_leakage():
    df = pd.DataFrame(
        {
            "symbol": ["BTCUSDT"] * 8,
            "open_time": pd.date_range("2024-01-01", periods=8, freq="h"),
            "close": [100.0, 101.0, 99.0, 102.0, 104.0, 103.0, 105.0, 106.0],
            "returns": [0.0, 0.01, -0.0198, 0.0303, 0.0196, -0.0096, 0.0194, 0.0095],
        }
    )

    targets = TargetBuilder.build_targets(df, horizon=2, direction_threshold=0.0)

    assert {"future_close", "future_return", "direction", "volatility"}.issubset(targets.columns)
    assert targets["direction"].dropna().isin([0, 1]).all()
    assert targets["future_close"].notna().any()
    assert targets["volatility"].tail(2).isna().all()


def test_targets_use_exact_future_horizon_and_future_returns():
    import numpy as np

    frame = pd.DataFrame({"symbol": ["BTC"] * 6, "open_time": pd.date_range("2024-01-01", periods=6, freq="h"), "close": [100., 110., 121., 121., 133.1, 146.41]})
    for horizon in (1, 4):
        result = TargetBuilder.build_targets(frame, horizon=horizon)
        expected_volatility = np.sqrt(sum(np.log(frame.close.iloc[i] / frame.close.iloc[i - 1]) ** 2 for i in range(1, horizon + 1)))
        assert result.loc[0, "future_close"] == frame.close.iloc[horizon]
        assert np.isclose(result.loc[0, "volatility"], expected_volatility)
        assert result["direction"].tail(horizon).isna().all()


def test_sequences_use_target_of_last_input_row():
    frame = pd.DataFrame({"symbol": ["BTC"] * 7, "open_time": pd.date_range("2024-01-01", periods=7, freq="h"), "close": [100., 101., 102., 103., 104., 105., 106.]})
    targets = TargetBuilder.build_targets(frame, horizon=2)
    sample = SequenceBuilder.build_sequences(targets, sequence_length=3, horizon=2, feature_columns=["close"])[0]
    assert sample["X"][-1, 0] == 102
    assert sample["y_price"] == 104


def test_sequence_builder_builds_windows_for_each_symbol():
    df = pd.DataFrame(
        {
            "symbol": ["BTCUSDT"] * 12 + ["ETHUSDT"] * 12,
            "open_time": list(pd.date_range("2024-01-01", periods=12, freq="h")) * 2,
            "close": [100 + i for i in range(12)] + [90 + i for i in range(12)],
            "returns": [0.0] * 24,
            "sma_14": [100.0] * 24,
            "rsi_14": [50.0] * 24,
        }
    )

    windows = SequenceBuilder.build_sequences(df, sequence_length=5, horizon=2, feature_columns=["close", "returns", "sma_14", "rsi_14"])

    assert len(windows) > 0
    assert windows[0]["X"].shape[0] == 5
    assert windows[0]["y_price"].shape == ()
