from __future__ import annotations

import time
from typing import Callable, Iterable, List, Optional

import pandas as pd


class BinanceDataLoader:
    """Utility class for normalizing OHLCV data returned by Binance."""

    @staticmethod
    def normalize_ohlcv(raw_rows: Iterable[List[object]], symbol: str) -> pd.DataFrame:
        if raw_rows is None:
            return pd.DataFrame()

        rows = list(raw_rows)
        if not rows:
            return pd.DataFrame()

        columns = [
            "open_time",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "close_time",
            "quote_asset_volume",
            "number_of_trades",
            "taker_buy_base_asset_volume",
            "taker_buy_quote_asset_volume",
            "ignore",
        ]

        df = pd.DataFrame(rows, columns=columns)
        df = df.drop(columns=["ignore"])
        df["symbol"] = symbol

        numeric_cols = [
            "open",
            "high",
            "low",
            "close",
            "volume",
            "quote_asset_volume",
            "taker_buy_base_asset_volume",
            "taker_buy_quote_asset_volume",
        ]
        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        df["open_time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
        df["close_time"] = pd.to_datetime(df["close_time"], unit="ms", utc=True)

        return df.sort_values("open_time").reset_index(drop=True)


class BinanceMarketCollector:
    """Simple market-data collector wrapping Binance historical data access."""

    def __init__(self, client: Optional[object] = None):
        self.client = client

    def _request(self, **kwargs: object) -> List[List[object]]:
        if self.client is None:
            raise ValueError("A Binance client is required to fetch market data.")
        attempts = int(kwargs.pop("retries", 3))
        last_error: Optional[Exception] = None
        for attempt in range(attempts):
            try:
                response = self.client.get_historical_klines(**kwargs)
                return list(response or [])
            except Exception as exc:
                last_error = exc
                if attempt == attempts - 1:
                    raise RuntimeError("Binance data request failed after retries.") from exc
                time.sleep(2**attempt)
        raise RuntimeError("Binance data request failed.") from last_error

    def fetch_symbol(
        self,
        symbol: str,
        interval: str,
        start_str: Optional[str] = None,
        end_str: Optional[str] = None,
        limit: int = 500,
    ) -> pd.DataFrame:
        if self.client is None:
            raise ValueError("A Binance client is required to fetch market data.")

        if not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000.")
        raw = self._request(
            symbol=symbol,
            interval=interval,
            start_str=start_str,
            end_str=end_str,
            limit=limit,
        )
        df = BinanceDataLoader.normalize_ohlcv(raw, symbol=symbol)
        return df

    def fetch_symbol_paginated(
        self,
        symbol: str,
        interval: str,
        start_str: Optional[str] = None,
        end_str: Optional[str] = None,
        limit: int = 1000,
        pages: int = 10,
    ) -> pd.DataFrame:
        """Fetch bounded pages and de-duplicate candles for reproducible storage."""
        if pages < 1:
            raise ValueError("pages must be positive.")
        frames = []
        current_start = start_str
        for _ in range(pages):
            rows = self._request(
                symbol=symbol,
                interval=interval,
                start_str=current_start,
                end_str=end_str,
                limit=limit,
            )
            page = BinanceDataLoader.normalize_ohlcv(rows, symbol=symbol)
            if page.empty:
                break
            frames.append(page)
            if len(page) < limit:
                break
            current_start = page["close_time"].iloc[-1].isoformat()
        if not frames:
            return pd.DataFrame()
        return (
            pd.concat(frames, ignore_index=True)
            .drop_duplicates(subset=["symbol", "open_time"])
            .sort_values("open_time")
            .reset_index(drop=True)
        )
