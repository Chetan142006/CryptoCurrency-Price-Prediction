"""Read-only smoke check of trained model inference on local closed candles."""

import pandas as pd
from sqlalchemy import text

from backend.app.core.settings import Settings
from backend.app.db.session import create_database_engine
from backend.app.prediction_api import forecast_from_candles, select_artifact


def main():
    engine = create_database_engine(Settings.from_environment().database_url)
    query = text("""SELECT a.symbol,c.open_time,c.open,c.high,c.low,c.close,c.volume
        FROM market_candles c JOIN assets a ON a.id=c.asset_id
        WHERE c.interval='1h' AND c.is_closed=true AND a.symbol IN ('BTCUSDT','ETHUSDT')
        ORDER BY a.symbol,c.open_time""")
    with engine.connect() as connection:
        frame = pd.read_sql(query, connection)
    for variant in ("single", "pair_with_relationship"):
        _, artifact = select_artifact("BTCUSDT", "ETHUSDT", 1, variant)
        result = forecast_from_candles(frame, artifact)
        print(f"{variant}: output finite, probability={result['direction_probability']:.4f}, origin={result['origin'].isoformat()}")
    engine.dispose()


if __name__ == "__main__":
    main()
