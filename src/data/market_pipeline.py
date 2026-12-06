from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Optional

import pandas as pd

from src.data.binance_client import BinanceMarketCollector


class BinanceMarketPipeline:
    """Collect and persist OHLCV data for multiple cryptocurrency symbols."""

    def __init__(self, client: Optional[object] = None, data_dir: Optional[str] = None):
        self.client = client
        self.data_dir = Path(data_dir or "data/raw")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.collector = BinanceMarketCollector(client=client)

    def fetch_symbols(
        self,
        symbols: Iterable[str],
        interval: str,
        start_str: Optional[str] = None,
        end_str: Optional[str] = None,
        limit: int = 500,
    ) -> pd.DataFrame:
        frames: List[pd.DataFrame] = []
        for symbol in symbols:
            df = self.collector.fetch_symbol(
                symbol=symbol,
                interval=interval,
                start_str=start_str,
                end_str=end_str,
                limit=limit,
            )
            if not df.empty:
                frames.append(df)

        if not frames:
            return pd.DataFrame()

        combined = pd.concat(frames, ignore_index=True, sort=False)
        combined = combined.sort_values(["symbol", "open_time"]).reset_index(drop=True)
        return combined

    def save_csv(self, df: pd.DataFrame, filename: str) -> Path:
        path = self.data_dir / filename
        df.to_csv(path, index=False)
        return path
