"""Seed records required by Version 1 of the application."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.models import Asset


SUPPORTED_ASSETS = (
    {"symbol": "BTCUSDT", "base_asset": "BTC", "quote_asset": "USDT", "display_name": "Bitcoin"},
    {"symbol": "ETHUSDT", "base_asset": "ETH", "quote_asset": "USDT", "display_name": "Ethereum"},
    {"symbol": "BNBUSDT", "base_asset": "BNB", "quote_asset": "USDT", "display_name": "Binance Coin"},
)


def seed_supported_assets(session: Session) -> None:
    """Insert BTC, ETH, and BNB once; safe to run repeatedly."""
    existing_symbols = set(session.scalars(select(Asset.symbol)).all())
    for asset_data in SUPPORTED_ASSETS:
        if asset_data["symbol"] not in existing_symbols:
            session.add(Asset(**asset_data))
    session.commit()
