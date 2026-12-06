from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable

import pandas as pd


def summarize_market_data(df: pd.DataFrame) -> Dict[str, object]:
    summary: Dict[str, object] = {"rows": int(len(df)), "columns": list(df.columns)}
    if df.empty:
        return summary
    summary["symbols"] = sorted(df["symbol"].dropna().unique().tolist()) if "symbol" in df else []
    summary["date_min"] = str(df["open_time"].min()) if "open_time" in df else None
    summary["date_max"] = str(df["open_time"].max()) if "open_time" in df else None
    summary["descriptive_statistics"] = df.select_dtypes("number").describe().round(6).to_dict()
    return summary


def create_eda_report(df: pd.DataFrame, output_dir: str | Path = "results/eda") -> Dict[str, object]:
    """Write reproducible CSV summaries and optional plots without requiring notebooks."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    summary = summarize_market_data(df)
    pd.DataFrame(summary.get("descriptive_statistics", {})).to_csv(output / "descriptive_statistics.csv")
    if not df.empty and {"symbol", "close"} <= set(df.columns):
        df.groupby("symbol")["close"].agg(["count", "min", "max", "mean", "std"]).to_csv(output / "price_summary.csv")
    try:
        import matplotlib.pyplot as plt
        for symbol, group in df.groupby("symbol"):
            group = group.sort_values("open_time")
            plt.figure(figsize=(10, 4))
            plt.plot(group["open_time"], group["close"])
            plt.title(f"{symbol} close price")
            plt.tight_layout()
            plt.savefig(output / f"{symbol}_close.png")
            plt.close()
    except ImportError:
        summary["plot_status"] = "matplotlib unavailable"
    return summary
