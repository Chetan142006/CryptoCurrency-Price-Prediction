"""Binance live hourly candles, reconnect recovery, and in-memory status."""

import asyncio
import json
import logging
from datetime import UTC, datetime

import websockets
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from backend.app.db.models import Asset, MarketCandle
from scripts.backfill_candles import HOUR_MS, SYMBOLS, backfill, candle_values

logger = logging.getLogger(__name__)


class LiveMarketService:
    """Own one exchange connection and persist closed candles idempotently."""

    def __init__(self, session_factory, rest_url: str, websocket_url: str):
        self.session_factory = session_factory
        self.rest_url = rest_url
        self.websocket_url = websocket_url.rstrip("/")
        self.status = "stopped"
        self.last_update = None
        self.candles = {}
        self._last_event = {}

    def snapshot(self):
        return {"status": self.status, "last_update": self.last_update, "candles": dict(self.candles)}

    def recover_closed_candles(self):
        """Fill missed candles after startup or reconnect; fail if recovery is incomplete."""
        now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
        end_ms = int(now.timestamp() * 1000)
        with self.session_factory() as session:
            for symbol in SYMBOLS:
                asset = session.scalar(select(Asset).where(Asset.symbol == symbol, Asset.is_supported.is_(True)))
                if asset is None:
                    raise ValueError(f"Missing supported asset: {symbol}")
                latest = session.scalar(select(func.max(MarketCandle.open_time)).where(
                    MarketCandle.asset_id == asset.id, MarketCandle.interval == "1h", MarketCandle.is_closed.is_(True)))
                if latest is None:
                    raise ValueError(f"No history for {symbol}; run the historical backfill first.")
                if latest.tzinfo is None:
                    if session.bind.dialect.name != "sqlite":
                        raise ValueError("Stored candle timestamp must include a timezone.")
                    latest = latest.replace(tzinfo=UTC)
                start_ms = int(latest.timestamp() * 1000) + HOUR_MS
                if start_ms < end_ms:
                    backfill(session, self.rest_url, symbol, asset.id, start_ms, end_ms)
                    count = session.scalar(select(func.count()).select_from(MarketCandle).where(
                        MarketCandle.asset_id == asset.id, MarketCandle.interval == "1h",
                        MarketCandle.open_time >= datetime.fromtimestamp(start_ms / 1000, UTC),
                        MarketCandle.open_time < now, MarketCandle.is_closed.is_(True)))
                    if count != (end_ms - start_ms) // HOUR_MS:
                        raise RuntimeError(f"Incomplete recovery for {symbol}; retrying before live status.")

    def store_closed(self, symbol: str, kline: dict):
        """Validate and insert one completed candle without overwriting history."""
        with self.session_factory() as session:
            asset = session.scalar(select(Asset).where(Asset.symbol == symbol, Asset.is_supported.is_(True)))
            if asset is None:
                raise ValueError(f"Unsupported asset: {symbol}")
            row = [kline["t"], kline["o"], kline["h"], kline["l"], kline["c"], kline["v"], kline["T"]]
            values = candle_values(row, asset.id, int(kline["t"]), int(kline["T"]) + 1)
            statement = insert(MarketCandle).values(values).on_conflict_do_nothing(
                index_elements=["asset_id", "interval", "open_time"])
            session.execute(statement)
            session.commit()

    async def handle_message(self, message: str):
        """Update the current candle; only closed events reach PostgreSQL."""
        envelope = json.loads(message)
        event = envelope.get("data", envelope)
        candle = event.get("k")
        if not isinstance(candle, dict) or event.get("s") not in SYMBOLS or candle.get("i") != "1h":
            return
        symbol = event["s"]
        event_order = (int(candle["t"]), int(event["E"]))
        if event_order <= self._last_event.get(symbol, (-1, -1)):
            return
        if candle.get("x") is True:
            await asyncio.to_thread(self.store_closed, symbol, candle)
        self._last_event[symbol] = event_order
        self.last_update = datetime.fromtimestamp(event["E"] / 1000, UTC).isoformat()
        self.candles[symbol] = {"symbol": symbol, "open_time": datetime.fromtimestamp(candle["t"] / 1000, UTC).isoformat(),
                                "open": float(candle["o"]), "high": float(candle["h"]), "low": float(candle["l"]),
                                "close": float(candle["c"]), "volume": float(candle["v"]), "is_closed": candle["x"],
                                "event_time": self.last_update}

    async def run(self):
        streams = "/".join(f"{symbol.lower()}@kline_1h" for symbol in SYMBOLS)
        url = f"{self.websocket_url}/stream?streams={streams}"
        delay = 1
        try:
            while True:
                try:
                    self.status = "connecting"
                    async with websockets.connect(url, open_timeout=15, ping_interval=20, close_timeout=5) as connection:
                        # Subscribe first, so updates arriving during REST recovery are buffered.
                        self.status = "recovering"
                        await asyncio.to_thread(self.recover_closed_candles)
                        self.status = "connected"
                        delay = 1
                        async for message in connection:
                            await self.handle_message(message)
                except asyncio.CancelledError:
                    raise
                except Exception:
                    logger.exception("Live market disconnected or recovery failed; retrying")
                    self.status = "reconnecting"
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, 60)
        finally:
            self.status = "stopped"
