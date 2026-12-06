import numpy as np
import pandas as pd

from src.features.rolling_correlation import RollingCorrelationEngine


def test_rolling_correlation_engine_builds_matrix_for_each_timestamp():
    df = pd.DataFrame(
        {
            "symbol": ["BTCUSDT", "BTCUSDT", "BTCUSDT", "ETHUSDT", "ETHUSDT", "ETHUSDT"],
            "open_time": pd.to_datetime([
                "2024-01-01 00:00:00+00:00",
                "2024-01-01 01:00:00+00:00",
                "2024-01-01 02:00:00+00:00",
                "2024-01-01 00:00:00+00:00",
                "2024-01-01 01:00:00+00:00",
                "2024-01-01 02:00:00+00:00",
            ]),
            "returns": [0.01, 0.02, 0.03, 0.02, 0.015, 0.025],
        }
    )

    engine = RollingCorrelationEngine(window=2)
    matrix = engine.compute(df)

    assert matrix.shape[0] == 3
    assert matrix.shape[1] == 2
    assert matrix.shape[2] == 2
    assert np.isfinite(matrix).all()


def test_correlation_uses_only_trailing_window():
    times = pd.date_range("2024-01-01", periods=4, freq="h")
    frame = pd.DataFrame({"symbol": ["A"] * 4 + ["B"] * 4, "open_time": list(times) * 2, "returns": [1, 2, 3, 4, 1, 2, 3, 2]})
    result = RollingCorrelationEngine(window=2).compute(frame)
    assert np.isclose(result[-1, 0, 1], -1)
