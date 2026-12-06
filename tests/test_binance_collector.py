from unittest.mock import MagicMock

import pandas as pd

from src.data.binance_client import BinanceMarketCollector


def test_market_collector_fetches_and_normalizes_klines():
    client = MagicMock()
    client.get_historical_klines.return_value = [
        [
            1700000000000,
            "100.0",
            "101.0",
            "99.5",
            "100.5",
            "1000.0",
            1700000059999,
            "1005000.0",
            10,
            "500.0",
            "500000.0",
            "0",
        ]
    ]

    collector = BinanceMarketCollector(client=client)
    df = collector.fetch_symbol(symbol="BTCUSDT", interval="1h", start_str="2023-11-14 00:00:00", end_str="2023-11-14 01:00:00")

    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert "symbol" in df.columns
    assert df.iloc[0]["symbol"] == "BTCUSDT"
    assert df.iloc[0]["close"] == 100.5
