from datetime import UTC, datetime

import pytest

from scripts.backfill_candles import HOUR_MS, candle_values, fetch_page


def test_candle_values_preserves_closed_candle_and_utc():
    start = 1_704_067_200_000
    row = [start, "10", "12", "9", "11", "50", start + HOUR_MS - 1]
    candle = candle_values(row, 1, start, start + HOUR_MS)
    assert candle["close"] == 11
    assert candle["open_time"] == datetime(2024, 1, 1, tzinfo=UTC)
    assert candle["is_closed"] is True


def test_candle_values_rejects_invalid_candle():
    start = 1_704_067_200_000
    row = [start, "10", "9", "8", "11", "50", start + HOUR_MS - 1]
    with pytest.raises(ValueError):
        candle_values(row, 1, start, start + HOUR_MS)


def test_fetch_page_sends_bounded_interval(monkeypatch):
    class Response:
        status_code = 200
        def raise_for_status(self):
            pass
        def json(self):
            return [[123]]

    def fake_get(url, params, timeout):
        assert params["startTime"] == 100
        assert params["endTime"] == 199
        assert params["limit"] == 1000
        return Response()

    monkeypatch.setattr("scripts.backfill_candles.requests.get", fake_get)
    assert fetch_page("https://example.test", "BTCUSDT", 100, 200) == [[123]]
