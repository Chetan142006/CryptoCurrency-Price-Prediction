import pandas as pd

from src.training.dataset_builder import DatasetBuilder


def test_dataset_builder_creates_time_aligned_windows_for_multiple_symbols():
    df = pd.DataFrame(
        {
            "symbol": ["BTCUSDT"] * 10 + ["ETHUSDT"] * 10,
            "open_time": list(pd.date_range("2024-01-01", periods=10, freq="h")) * 2,
            "close": [100 + i for i in range(10)] + [90 + i for i in range(10)],
            "returns": [0.01] * 20,
        }
    )

    dataset = DatasetBuilder(sequence_length=4, horizon=1).build_dataset(df, feature_columns=["close", "returns"])

    assert dataset["X"].shape[1:] == (4, 2)
    assert dataset["y_price"].shape[0] == dataset["X"].shape[0]
    assert dataset["y_direction"].shape[0] == dataset["X"].shape[0]
    assert dataset["y_volatility"].shape[0] == dataset["X"].shape[0]
