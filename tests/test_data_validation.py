import pandas as pd

from src.data.validation import DataValidator


def test_data_validator_detects_duplicate_and_time_issues():
    df = pd.DataFrame(
        {
            "symbol": ["BTCUSDT", "BTCUSDT", "BTCUSDT"],
            "open_time": pd.to_datetime([
                "2024-01-01 00:00:00+00:00",
                "2024-01-01 00:00:00+00:00",
                "2024-01-01 00:30:00+00:00",
            ]),
            "close": [100.0, 100.0, 110.0],
            "volume": [10.0, 10.0, 15.0],
        }
    )

    report = DataValidator.validate_market_frame(df)

    assert report["duplicate_rows"] == 1
    assert report["time_sorted"] is False
    assert report["missing_values"]["close"] == 0


def test_data_validator_reports_missing_values_and_sorting_status():
    df = pd.DataFrame(
        {
            "symbol": ["ETHUSDT", "ETHUSDT"],
            "open_time": pd.to_datetime([
                "2024-01-01 01:00:00+00:00",
                "2024-01-01 00:00:00+00:00",
            ]),
            "close": [None, 95.0],
            "volume": [12.0, 8.0],
        }
    )

    report = DataValidator.validate_market_frame(df)

    assert report["missing_values"]["close"] == 1
    assert report["time_sorted"] is False
    assert report["total_rows"] == 2
