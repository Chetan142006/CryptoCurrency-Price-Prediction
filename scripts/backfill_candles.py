"""Download and store closed Binance hourly candles without replacing raw data."""

from __future__ import annotations

import argparse
import time
from datetime import UTC, datetime, timedelta

import requests
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from backend.app.core.settings import Settings
from backend.app.db.models import Asset, MarketCandle
from backend.app.db.session import create_database_engine, create_session_factory

SYMBOLS = ("BTCUSDT", "ETHUSDT", "BNBUSDT")
HOUR_MS = 3_600_000


def fetch_page(url: str, symbol: str, start_ms: int, end_ms: int) -> list:
    """Fetch one bounded page, retrying transient failures."""
    for attempt in range(4):
        try:
            response = requests.get(
                f"{url.rstrip('/')}/api/v3/klines",
                params={"symbol": symbol, "interval": "1h", "startTime": start_ms,
                        "endTime": end_ms - 1, "limit": 1000},
                timeout=30,
            )
            if response.status_code == 429 or response.status_code >= 500:
                response.raise_for_status()
            response.raise_for_status()
            return response.json()
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as error:
            status = error.response.status_code if isinstance(error, requests.HTTPError) else None
            if attempt == 3 or (status is not None and status != 429 and status < 500):
                raise RuntimeError(f"Binance request failed for {symbol}; backfill can be rerun safely.") from error
            retry_after = error.response.headers.get("Retry-After", "") if status == 429 else ""
            time.sleep(float(retry_after) if retry_after.isdigit() else 2 ** attempt)
    return []


def candle_values(row: list, asset_id: int, start_ms: int, end_ms: int) -> dict:
    """Validate and convert one closed candle, keeping its original OHLCV values."""
    import math

    opened, closed = int(row[0]), int(row[6])
    open_price, high, low, close, volume = map(float, row[1:6])
    if (opened % HOUR_MS or opened < start_ms or opened >= end_ms or
            closed >= end_ms or closed != opened + HOUR_MS - 1 or
            not all(map(math.isfinite, (open_price, high, low, close, volume))) or
            min(open_price, high, low, close) <= 0 or volume < 0 or
            high < max(open_price, close, low) or low > min(open_price, close, high)):
        raise ValueError(f"Invalid or incomplete candle at {opened}; no values were fabricated.")
    return dict(asset_id=asset_id, interval="1h", open_time=datetime.fromtimestamp(opened / 1000, UTC),
                close_time=datetime.fromtimestamp(closed / 1000, UTC), open=open_price, high=high,
                low=low, close=close, volume=volume, is_closed=True, source="binance")


def backfill(session, url: str, symbol: str, asset_id: int, start_ms: int, end_ms: int) -> None:
    """Insert each page idempotently and report gaps across the requested range."""
    cursor = start_ms
    fetched = inserted = gaps = 0
    while cursor < end_ms:
        rows = fetch_page(url, symbol, cursor, end_ms)
        if not rows:
            gaps += (end_ms - cursor) // HOUR_MS
            break
        records = []
        for row in rows:
            opened = int(row[0])
            if opened < cursor:
                raise ValueError(f"Binance returned duplicate or unordered candles for {symbol}.")
            gaps += (opened - cursor) // HOUR_MS
            records.append(candle_values(row, asset_id, start_ms, end_ms))
            cursor = opened + HOUR_MS
        statement = insert(MarketCandle).values(records).on_conflict_do_nothing(
            index_elements=["asset_id", "interval", "open_time"]
        ).returning(MarketCandle.id)
        inserted_count = len(session.execute(statement).scalars().all())
        session.commit()
        fetched += len(records)
        inserted += inserted_count
    print(f"{symbol}: fetched={fetched}, inserted={inserted}, already_present={fetched - inserted}, missing_hours={gaps}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Backfill closed hourly Binance candles into PostgreSQL.")
    parser.add_argument("--days", type=int, default=7, help="Number of complete UTC days to collect (default: 7).")
    args = parser.parse_args()
    if not 1 <= args.days <= 1095:
        parser.error("--days must be between 1 and 1095.")
    end = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(days=args.days)
    start_ms, end_ms = int(start.timestamp() * 1000), int(end.timestamp() * 1000)
    settings = Settings.from_environment()
    engine = create_database_engine(settings.database_url)
    if engine.dialect.name != "postgresql":
        raise ValueError("This backfill requires PostgreSQL.")
    print(f"Closed hourly candles from {start.isoformat()} to {end.isoformat()} (end exclusive)")
    with create_session_factory(engine)() as session:
        for symbol in SYMBOLS:
            asset = session.scalar(select(Asset).where(Asset.symbol == symbol, Asset.is_supported.is_(True)))
            if asset is None:
                raise ValueError(f"Supported asset {symbol} is missing. Run database initialization first.")
            backfill(session, settings.binance_rest_url, symbol, asset.id, start_ms, end_ms)


if __name__ == "__main__":
    main()
