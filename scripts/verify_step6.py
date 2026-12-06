"""Verify pair dataset creation against stored PostgreSQL market candles."""

import pandas as pd
from sqlalchemy import text

from backend.app.core.settings import Settings
from backend.app.db.session import create_database_engine
from src.training.paired_dataset import build_paired_dataset


def main():
    engine = create_database_engine(Settings.from_environment().database_url)
    query = text("""SELECT a.symbol, c.open_time, c.open, c.high, c.low, c.close, c.volume, c.is_closed
        FROM market_candles c JOIN assets a ON a.id = c.asset_id
        WHERE c.interval = '1h' AND c.is_closed = true ORDER BY a.symbol, c.open_time""")
    with engine.connect() as connection:
        frame = pd.read_sql(query, connection)
    for target, partner in (("BTCUSDT", "ETHUSDT"), ("ETHUSDT", "BNBUSDT"), ("BNBUSDT", "BTCUSDT")):
        for horizon in (1, 4):
            result = build_paired_dataset(frame, target, partner, horizon=horizon)
            counts = {name: len(split.single) for name, split in result["splits"].items()}
            print(f"{target} <- {partner}, {horizon}h: {counts}")


if __name__ == "__main__":
    main()
