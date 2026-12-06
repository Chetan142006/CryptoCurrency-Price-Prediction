from __future__ import annotations

from typing import Dict, Any

import pandas as pd


class DataValidator:
    """Validation utilities for market and feature datasets."""

    @staticmethod
    def validate_market_frame(df: pd.DataFrame) -> Dict[str, Any]:
        if df.empty:
            return {
                "total_rows": 0,
                "duplicate_rows": 0,
                "missing_values": {},
                "time_sorted": True,
                "date_min": None,
                "date_max": None,
            }

        df = df.copy()
        if "open_time" in df.columns:
            df["open_time"] = pd.to_datetime(df["open_time"], errors="coerce")

        key_cols = [c for c in ["symbol", "open_time"] if c in df.columns]
        duplicate_rows = int(df.duplicated(subset=key_cols).sum()) if key_cols else 0

        if "open_time" in df.columns:
            if "symbol" in df.columns:
                sorted_df = df.sort_values(["symbol", "open_time"], kind="mergesort").reset_index(drop=True)
            else:
                sorted_df = df.sort_values("open_time", kind="mergesort").reset_index(drop=True)
            time_sorted = bool(
                duplicate_rows == 0 and df.reset_index(drop=True).equals(sorted_df)
            )
        else:
            time_sorted = True

        missing_values = df.isna().sum().to_dict()

        date_min = df["open_time"].min() if "open_time" in df.columns else None
        date_max = df["open_time"].max() if "open_time" in df.columns else None

        return {
            "total_rows": int(len(df)),
            "duplicate_rows": duplicate_rows,
            "missing_values": missing_values,
            "time_sorted": time_sorted,
            "date_min": date_min,
            "date_max": date_max,
        }
