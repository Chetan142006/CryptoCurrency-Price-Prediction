from unittest.mock import MagicMock

import pandas as pd

from src.data.market_pipeline import BinanceMarketPipeline


def test_market_pipeline_fetches_multiple_symbols_and_combines_them():
    client = MagicMock()
    client.get_historical_klines.side_effect = [
        [
            [1700000000000, "100.0", "101.0", "99.5", "100.5", "1000.0", 1700000059999, "1005000.0", 10, "500.0", "500000.0", "0"],
        ],
        [
            [1700000000000, "90.0", "95.0", "89.0", "94.0", "900.0", 1700000059999, "900000.0", 8, "450.0", "450000.0", "0"],
        ],
    ]

    pipeline = BinanceMarketPipeline(client=client, data_dir="data/raw")
    df = pipeline.fetch_symbols(["BTCUSDT", "ETHUSDT"], interval="1h", limit=500)

    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert df["symbol"].nunique() == 2
    assert set(df["symbol"].unique()) == {"BTCUSDT", "ETHUSDT"}
