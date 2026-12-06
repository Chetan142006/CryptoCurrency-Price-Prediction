import pandas as pd

from src.data.binance_client import BinanceDataLoader


def test_normalize_ohlcv_dataframe_has_expected_columns():
    sample = [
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

    loader = BinanceDataLoader()
    df = loader.normalize_ohlcv(sample, symbol="BTCUSDT")

    expected_columns = {
        "open_time",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "close_time",
        "quote_asset_volume",
        "number_of_trades",
        "taker_buy_base_asset_volume",
        "taker_buy_quote_asset_volume",
        "symbol",
    }

    assert set(df.columns) >= expected_columns
    assert df.iloc[0]["symbol"] == "BTCUSDT"
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 1
