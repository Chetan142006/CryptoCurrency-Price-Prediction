"""Run a bounded live-stream check without starting a persistent server."""

import asyncio

from backend.app.core.settings import Settings
from backend.app.db.session import create_database_engine, create_session_factory
from backend.app.live_market import LiveMarketService


async def main():
    settings = Settings.from_environment()
    engine = create_database_engine(settings.database_url)
    service = LiveMarketService(create_session_factory(engine), settings.binance_rest_url, settings.binance_websocket_url)
    task = asyncio.create_task(service.run())
    try:
        for _ in range(30):
            await asyncio.sleep(1)
            snapshot = service.snapshot()
            if snapshot["status"] == "connected" and len(snapshot["candles"]) == 3:
                print("Connected and received hourly candle updates for BTCUSDT, ETHUSDT, and BNBUSDT.")
                return
        raise RuntimeError(f"Live stream did not receive all symbols; status={service.status}, received={list(service.candles)}")
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
