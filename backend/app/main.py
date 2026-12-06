"""Local application entry point.

This server is intentionally small in Step 2. Feature endpoints are added only
after their supporting data and authentication layers exist.
"""

import asyncio
import os
from contextlib import asynccontextmanager, suppress

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.settings import Settings
from backend.app.db.session import create_database_engine, create_session_factory
from backend.app.live_market import LiveMarketService
from backend.app.auth import router as auth_router, current_user
from backend.app.market_api import router as market_router
from backend.app.prediction_api import router as prediction_router, run_settlement_worker


settings = Settings.from_environment()

@asynccontextmanager
async def lifespan(application: FastAPI):
    """Optionally run one local live collector with the API process."""
    application.state.live_market = None
    application.state.session_factory = None
    application.state.frontend_origin = settings.frontend_origin
    application.state.secure_cookies = settings.environment == "production"
    task = None
    settlement_task = None
    engine = None
    if settings.database_url:
        engine = create_database_engine(settings.database_url)
        application.state.session_factory = create_session_factory(engine)
        settlement_task = asyncio.create_task(run_settlement_worker(application.state.session_factory))
    if os.getenv("LIVE_MARKET_ENABLED", "false").lower() == "true":
        if engine is None:
            raise RuntimeError("DATABASE_URL is required for live market data")
        service = LiveMarketService(application.state.session_factory, settings.binance_rest_url, settings.binance_websocket_url)
        application.state.live_market = service
        task = asyncio.create_task(service.run())
    try:
        yield
    finally:
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        if settlement_task:
            settlement_task.cancel()
            with suppress(asyncio.CancelledError):
                await settlement_task
        if engine:
            engine.dispose()


app = FastAPI(
    title="Crypto Forecasting Web API",
    version="2.0.0",
    description="Backend foundation for the cryptocurrency forecasting website.",
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin], allow_credentials=True,
                   allow_methods=["GET", "POST", "DELETE"], allow_headers=["Content-Type"])
app.include_router(auth_router)
app.include_router(market_router)
app.include_router(prediction_router)


@app.get("/health")
def health() -> dict[str, str]:
    """Return a dependency-free health response for local startup checks."""
    return {"status": "ok", "environment": settings.environment}


@app.get("/market/live")
def live_market(request: Request, user=Depends(current_user)) -> dict:
    """Return local live status and the latest forming or closed candle."""
    service = getattr(request.app.state, "live_market", None)
    return service.snapshot() if service else {"status": "disabled", "last_update": None, "candles": {}}
