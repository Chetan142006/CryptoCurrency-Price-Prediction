import asyncio
import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from backend.app.live_market import LiveMarketService
from backend.app.main import live_market
from backend.app.db.models import Asset, Base, MarketCandle


def message(closed=False, event_time=1704067201000):
    return json.dumps({"data": {"s": "BTCUSDT", "E": event_time, "k": {
        "i": "1h", "t": 1704067200000, "T": 1704070799999,
        "o": "100", "h": "102", "l": "99", "c": "101", "v": "20", "x": closed}}})


def test_forming_candle_is_visible_but_not_persisted():
    service = LiveMarketService(None, "https://example.test", "wss://example.test")
    writes = []
    service.store_closed = lambda symbol, candle: writes.append(symbol)
    asyncio.run(service.handle_message(message()))
    assert service.snapshot()["candles"]["BTCUSDT"]["close"] == 101
    assert service.snapshot()["candles"]["BTCUSDT"]["is_closed"] is False
    assert writes == []


def test_closed_candle_persists_and_old_event_is_ignored():
    service = LiveMarketService(None, "https://example.test", "wss://example.test")
    writes = []
    service.store_closed = lambda symbol, candle: writes.append(symbol)
    async def run():
        await service.handle_message(message(True, 1704070800000))
        await service.handle_message(message(False, 1704067201000))
    asyncio.run(run())
    assert writes == ["BTCUSDT"]
    assert service.snapshot()["candles"]["BTCUSDT"]["is_closed"] is True


def test_live_endpoint_reports_disabled_before_start():
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(live_market=None)))
    assert live_market(request)["status"] == "disabled"


def test_recovery_fills_missed_candles_and_repeat_is_idempotent(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'market.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    old = now - timedelta(hours=3)
    with factory() as session:
        asset = Asset(symbol="BTCUSDT", base_asset="BTC", quote_asset="USDT", display_name="Bitcoin")
        session.add(asset)
        session.flush()
        session.add(MarketCandle(asset_id=asset.id, interval="1h", open_time=old,
                                 close_time=old + timedelta(hours=1, milliseconds=-1),
                                 open=100, high=102, low=99, close=101, volume=20, is_closed=True))
        session.commit()
    monkeypatch.setattr("backend.app.live_market.SYMBOLS", ("BTCUSDT",))
    def fake_page(url, symbol, start_ms, end_ms):
        return [[timestamp, "100", "102", "99", "101", "20", timestamp + 3_600_000 - 1]
                for timestamp in range(start_ms, end_ms, 3_600_000)]
    monkeypatch.setattr("scripts.backfill_candles.fetch_page", fake_page)
    service = LiveMarketService(factory, "https://example.test", "wss://example.test")
    service.recover_closed_candles()
    service.recover_closed_candles()
    with factory() as session:
        assert session.scalar(select(func.count()).select_from(MarketCandle)) == 3
    engine.dispose()
