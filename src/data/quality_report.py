from __future__ import annotations

from pathlib import Path
from typing import Dict

import json
import pandas as pd

from src.data.preprocessing import preprocess_market_frame


def build_quality_report(df: pd.DataFrame, output_path: str | Path | None = None) -> Dict[str, object]:
    processed, preprocessing = preprocess_market_frame(df)
    report: Dict[str, object] = {
        "preprocessing": preprocessing,
        "rows": int(len(processed)),
        "symbols": sorted(processed["symbol"].dropna().unique().tolist()) if "symbol" in processed else [],
        "missing_values": {key: int(value) for key, value in processed.isna().sum().items()},
        "duplicate_keys": int(processed.duplicated(["symbol", "open_time"]).sum()) if {"symbol", "open_time"} <= set(processed.columns) else 0,
    }
    if output_path is not None:
        Path(output_path).write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    return report
