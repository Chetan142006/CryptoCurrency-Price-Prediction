from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, Iterable, List

import numpy as np
import pandas as pd
from binance.client import Client

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.data.real_data_pipeline import RealMarketDataPipeline
from src.features.targets import TargetBuilder
from src.training.evaluation import compute_regression_metrics
from src.training.run_experiment import build_experiment_report

DEFAULT_FEATURES = ["close", "returns", "sma_14", "ema_12", "rsi_14"]


def _rolling_correlation(returns: np.ndarray, end: int, window: int) -> np.ndarray:
    history = returns[max(0, end - window + 1): end + 1]
    num_coins = returns.shape[1]
    if history.shape[0] < 2:
        return np.eye(num_coins, dtype=np.float32)

    correlation = np.corrcoef(history, rowvar=False)
    correlation = np.atleast_2d(np.nan_to_num(correlation, nan=0.0, posinf=0.0, neginf=0.0))
    np.fill_diagonal(correlation, 1.0)
    return correlation.astype(np.float32)


def build_aligned_dataset(
    frame: pd.DataFrame,
    symbols: Iterable[str],
    feature_columns: List[str],
    sequence_length: int,
    horizon: int,
    correlation_window: int,
) -> Dict[str, np.ndarray]:
    symbols = list(symbols)
    data = TargetBuilder.build_targets(frame, horizon=horizon)
    grouped = {
        symbol: data[data["symbol"] == symbol].sort_values("open_time").set_index("open_time")
        for symbol in symbols
    }
    common_times = sorted(set.intersection(*(set(group.index) for group in grouped.values())))
    if len(common_times) < sequence_length + horizon:
        raise ValueError("Not enough aligned timestamps for the requested sequence length and horizon.")
    if (pd.Series(pd.to_datetime(common_times, utc=True)).diff().dropna() != pd.Timedelta(hours=1)).any():
        raise ValueError("Aligned samples require consecutive hourly timestamps across all symbols.")

    feature_values = np.stack(
        [grouped[symbol].loc[common_times, feature_columns].to_numpy(dtype=np.float32) for symbol in symbols],
        axis=1,
    )
    returns = np.stack(
        [grouped[symbol].loc[common_times, "returns"].to_numpy(dtype=np.float32) for symbol in symbols],
        axis=1,
    )
    target = grouped[symbols[0]].loc[common_times]

    x_multi: List[np.ndarray] = []
    correlations: List[np.ndarray] = []
    y_price: List[float] = []
    y_return: List[float] = []
    naive_price: List[float] = []
    y_direction: List[float] = []
    y_volatility: List[float] = []

    for end in range(sequence_length - 1, len(common_times) - horizon):
        start = end - sequence_length + 1
        x_multi.append(feature_values[start: end + 1].transpose(1, 0, 2))
        correlations.append(_rolling_correlation(returns, end, correlation_window))
        y_price.append(float(target.iloc[end]["future_close"]))
        y_return.append(float(target.iloc[end]["future_return"]))
        naive_price.append(float(feature_values[end, 0, 0]))
        y_direction.append(float(target.iloc[end]["direction"]))
        y_volatility.append(float(target.iloc[end]["volatility"]))

    x_relational = np.asarray(x_multi, dtype=np.float32)
    correlation_matrix = np.asarray(correlations, dtype=np.float32)
    y_price_array = np.asarray(y_price, dtype=np.float32)
    y_direction_array = np.asarray(y_direction, dtype=np.float32)
    y_volatility_array = np.asarray(y_volatility, dtype=np.float32)

    train_end = int(len(x_relational) * 0.7)
    train_features = x_relational[:train_end]
    feature_mean = train_features.mean(axis=(0, 1, 2), keepdims=True)
    feature_std = train_features.std(axis=(0, 1, 2), keepdims=True)
    feature_std = np.where(feature_std < 1e-8, 1.0, feature_std)
    x_relational = (x_relational - feature_mean) / feature_std

    return {
        "X": x_relational[:, 0],
        "X_relational": x_relational,
        "correlation_matrix": correlation_matrix,
        "y_price": y_price_array,
        "y_return": np.asarray(y_return, dtype=np.float32),
        "naive_price": np.asarray(naive_price, dtype=np.float32),
        "y_direction": y_direction_array,
        "y_volatility": y_volatility_array,
        "symbols": np.asarray(symbols),
        "timestamps": np.asarray(common_times[sequence_length - 1: len(common_times) - horizon]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch public Binance data and run the three-model comparison.")
    parser.add_argument("--symbols", nargs="+", default=["BTCUSDT", "ETHUSDT", "BNBUSDT"], help="USDT symbols, with the first as the target coin.")
    parser.add_argument("--interval", default="1h")
    parser.add_argument("--limit", type=int, default=1000, help="Number of recent klines per symbol, maximum 1000 for one request.")
    parser.add_argument("--sequence-length", type=int, default=48)
    parser.add_argument("--horizon", type=int, default=1)
    parser.add_argument("--correlation-window", type=int, default=48)
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--hidden-dim", type=int, default=16)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--output-dir", default="results")
    args = parser.parse_args()

    if len(args.symbols) < 2:
        raise ValueError("At least two symbols are required for a cross-coin experiment.")
    if not 1 <= args.limit <= 1000:
        raise ValueError("--limit must be between 1 and 1000.")

    client = Client()
    pipeline = RealMarketDataPipeline(client=client)
    frame = pipeline.collect_multiple_symbols(args.symbols, interval=args.interval, limit=args.limit)
    if frame.empty:
        raise RuntimeError("Binance returned no market data.")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_path = output_dir / "binance_ohlcv.csv"
    frame.to_csv(raw_path, index=False)

    dataset = build_aligned_dataset(
        frame,
        symbols=args.symbols,
        feature_columns=DEFAULT_FEATURES,
        sequence_length=args.sequence_length,
        horizon=args.horizon,
        correlation_window=args.correlation_window,
    )
    report = build_experiment_report(
        dataset,
        input_dim=len(DEFAULT_FEATURES),
        hidden_dim=args.hidden_dim,
        epochs=args.epochs,
        lr=args.lr,
        target_key="y_return",
    )
    validation_start = int(len(dataset["X"]) * 0.7)
    validation_end = int(len(dataset["X"]) * 0.85)
    report["naive_last_close"] = {
        "model": "last_close",
        "metrics": compute_regression_metrics(
            dataset["y_price"][validation_start:validation_end],
            dataset["naive_price"][validation_start:validation_end],
        ),
    }
    report["naive_zero_return"] = {
        "model": "zero_return",
        "metrics": compute_regression_metrics(
            dataset["y_return"][validation_start:validation_end],
            np.zeros(validation_end - validation_start, dtype=np.float32),
        ),
    }
    report["data"] = {
        "source": "Binance public klines API",
        "symbols": args.symbols,
        "interval": args.interval,
        "requested_limit_per_symbol": args.limit,
        "raw_rows": int(len(frame)),
        "aligned_samples": int(len(dataset["X"])),
        "sequence_length": args.sequence_length,
        "horizon": args.horizon,
        "correlation_window": args.correlation_window,
        "target": "next_period_simple_return",
        "raw_data_path": str(raw_path),
    }

    report["summary"]["naive_last_close_mae"] = report["naive_last_close"]["metrics"]["mae"]
    report["summary"]["naive_zero_return_mae"] = report["naive_zero_return"]["metrics"]["mae"]
    report_path = output_dir / "real_binance_experiment.json"
    report_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps(report["data"] | report["summary"], indent=2, default=str))
    print(f"Saved raw data to {raw_path}")
    print(f"Saved report to {report_path}")


if __name__ == "__main__":
    main()
