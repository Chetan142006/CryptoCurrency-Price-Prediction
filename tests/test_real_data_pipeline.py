from unittest.mock import MagicMock

import pandas as pd

from src.data.real_data_pipeline import RealMarketDataPipeline


def test_real_market_data_pipeline_collects_and_features_multiple_symbols():
    client = MagicMock()
    client.get_historical_klines.side_effect = [
        [
            [1700000000000, "100.0", "101.0", "99.5", "100.5", "1000.0", 1700000059999, "1005000.0", 10, "500.0", "500000.0", "0"],
            [1700000060000, "100.5", "102.0", "100.0", "101.5", "1100.0", 1700000119999, "1015000.0", 11, "550.0", "550000.0", "0"],
        ],
        [
            [1700000000000, "90.0", "91.0", "89.0", "90.5", "900.0", 1700000059999, "900000.0", 9, "450.0", "450000.0", "0"],
            [1700000060000, "90.5", "92.0", "90.0", "91.0", "950.0", 1700000119999, "950000.0", 10, "500.0", "500000.0", "0"],
        ],
    ]

    pipeline = RealMarketDataPipeline(client=client)
    df = pipeline.collect_multiple_symbols(["BTCUSDT", "ETHUSDT"], interval="1h", limit=500)

    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert df["symbol"].nunique() == 2
    assert {"returns", "sma_14", "ema_12", "ema_26", "rsi_14"}.issubset(df.columns)
