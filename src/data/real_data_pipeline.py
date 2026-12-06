from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Iterable, List, Optional

import pandas as pd

from src.data.binance_client import BinanceMarketCollector
from src.data.validation import DataValidator
from src.data.preprocessing import preprocess_market_frame
from src.data.quality_report import build_quality_report
from src.features.technical_indicators import FeatureEngineer


class RealMarketDataPipeline:
    """End-to-end market-data pipeline for a small group of crypto symbols."""

    def __init__(self, client: Optional[object] = None):
        self.client = client
        self.collector = BinanceMarketCollector(client=client)

    def collect_symbol(
        self,
        symbol: str,
        interval: str = "1h",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 500,
        pages: int = 1,
        quality_report_path: Optional[str] = None,
    ) -> pd.DataFrame:
        if self.client is None:
            raise ValueError("A Binance client object is required to collect live market data.")

        df = self.collector.fetch_symbol_paginated(
            symbol=symbol, interval=interval, start_str=start_date,
            end_str=end_date, limit=limit, pages=pages,
        )

        if df.empty:
            return df

        validation = DataValidator.validate_market_frame(df)
        if validation["duplicate_rows"] > 0:
            df = df.drop_duplicates(subset=["symbol", "open_time"]).reset_index(drop=True)

        df, _ = preprocess_market_frame(df, interval=interval)
        if quality_report_path:
            build_quality_report(df, quality_report_path)
        df = df.sort_values("open_time").reset_index(drop=True)
        df = FeatureEngineer().build_features(df)
        return df

    def collect_multiple_symbols(
        self,
        symbols: Iterable[str],
        interval: str = "1h",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 500,
        pages: int = 1,
        quality_report_dir: Optional[str] = None,
    ) -> pd.DataFrame:
        frames: List[pd.DataFrame] = []
        for symbol in symbols:
            report_path = None
            if quality_report_dir:
                report_path = str(Path(quality_report_dir) / f"{symbol}_quality.json")
            frame = self.collect_symbol(
                symbol, interval=interval, start_date=start_date, end_date=end_date,
                limit=limit, pages=pages, quality_report_path=report_path,
            )
            if not frame.empty:
                frames.append(frame)

        if not frames:
            return pd.DataFrame()

        combined = pd.concat(frames, ignore_index=True)
        combined = combined.sort_values(["symbol", "open_time"]).reset_index(drop=True)
        return combined
