"""Force one real Binance stream disconnect and confirm automatic recovery."""

import asyncio

import websockets

from backend.app.core.settings import Settings
from backend.app.db.session import create_database_engine, create_session_factory
from backend.app.live_market import LiveMarketService


class TrackedService(LiveMarketService):
    def __init__(self, *args):
        super().__init__(*args)
        self.recoveries = 0
        self.connection = None

    def recover_closed_candles(self):
        super().recover_closed_candles()
        self.recoveries += 1


class TrackedConnection:
    def __init__(self, original, service):
        self.original = original
        self.service = service

    async def __aenter__(self):
        self.service.connection = await self.original.__aenter__()
        return self.service.connection

    async def __aexit__(self, *args):
        self.service.connection = None
        return await self.original.__aexit__(*args)


async def wait_for(predicate, timeout=45):
    async with asyncio.timeout(timeout):
        while not predicate():
            await asyncio.sleep(.25)


async def main():
    settings = Settings.from_environment()
    engine = create_database_engine(settings.database_url)
    service = TrackedService(create_session_factory(engine), settings.binance_rest_url, settings.binance_websocket_url)
    original_connect = websockets.connect
    def tracked_connect(*args, **kwargs):
        return TrackedConnection(original_connect(*args, **kwargs), service)
    websockets.connect = tracked_connect
    task = asyncio.create_task(service.run())
    try:
        await wait_for(lambda: service.status == "connected" and len(service.candles) == 3)
        before = dict(service._last_event)
        print("Initial connection received all three assets.", flush=True)
        await service.connection.close(code=1011, reason="Controlled reconnect verification")
        await wait_for(lambda: service.recoveries >= 2 and service.status == "connected")
        await wait_for(lambda: all(service._last_event.get(symbol, (-1, -1)) > previous for symbol, previous in before.items()))
        print(f"Reconnected; recovery completed {service.recoveries} times; fresh updates received for all assets.")
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        websockets.connect = original_connect
        engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
