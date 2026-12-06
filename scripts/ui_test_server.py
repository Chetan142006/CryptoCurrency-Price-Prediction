"""Run a disposable local UI test backend; never connects to the user's database."""

import math
import os
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import uvicorn
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.auth import hash_password
from backend.app.db.models import Asset, Base, MarketCandle, User


def main():
    with tempfile.TemporaryDirectory(prefix="coinfluence-ui-") as folder:
        database_url = f"sqlite:///{Path(folder).as_posix()}/ui.db"
        engine = create_engine(database_url)
        Base.metadata.create_all(engine)
        now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
        with Session(engine) as session:
            session.add(User(name="Demo Researcher", email="ui-test@example.test", password_hash=hash_password("local-test-password")))
            for symbol, base in (("BTCUSDT", 68000), ("ETHUSDT", 3500), ("BNBUSDT", 600)):
                asset = Asset(symbol=symbol, base_asset=symbol[:-4], quote_asset="USDT", display_name=symbol[:-4])
                session.add(asset)
                session.flush()
                for hour in range(300):
                    start = now - timedelta(hours=300-hour)
                    close = base * (1 + .02 * math.sin(hour / 15) + hour / 10000)
                    session.add(MarketCandle(asset_id=asset.id, interval="1h", open_time=start,
                        close_time=start + timedelta(hours=1, milliseconds=-1), open=close,
                        high=close * 1.005, low=close * .995, close=close, volume=100 + hour % 13, is_closed=True))
            session.commit()
        engine.dispose()
        os.environ["DATABASE_URL"] = database_url
        os.environ["FRONTEND_ORIGIN"] = "http://localhost:3001"
        os.environ["LIVE_MARKET_ENABLED"] = "false"
        from backend.app.main import app
        uvicorn.run(app, host="localhost", port=8001, log_level="warning")


if __name__ == "__main__":
    main()
