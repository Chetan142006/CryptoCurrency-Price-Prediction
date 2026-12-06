from sqlalchemy import create_engine, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.db.models import Asset, Base, MarketCandle
from backend.app.db.seed import seed_supported_assets


def test_initial_schema_creates_core_tables():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    table_names = set(inspect(engine).get_table_names())

    assert {"users", "assets", "market_candles", "asset_pairs", "predictions", "model_versions"} <= table_names


def test_seed_supported_assets_is_safe_to_repeat():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_supported_assets(session)
        seed_supported_assets(session)
        symbols = set(session.scalars(select(Asset.symbol)).all())

    assert symbols == {"BTCUSDT", "ETHUSDT", "BNBUSDT"}


def test_market_candle_rejects_duplicate_asset_interval_and_open_time():
    from datetime import datetime, timedelta

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    open_time = datetime(2026, 1, 1)

    with Session(engine) as session:
        asset = Asset(symbol="BTCUSDT", base_asset="BTC", quote_asset="USDT", display_name="Bitcoin")
        session.add(asset)
        session.commit()
        first = MarketCandle(asset_id=asset.id, interval="1h", open_time=open_time, close_time=open_time + timedelta(hours=1), open=1, high=2, low=1, close=2, volume=10)
        second = MarketCandle(asset_id=asset.id, interval="1h", open_time=open_time, close_time=open_time + timedelta(hours=1), open=1, high=2, low=1, close=2, volume=10)
        session.add_all([first, second])
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
        else:
            raise AssertionError("Duplicate candle key was accepted.")
