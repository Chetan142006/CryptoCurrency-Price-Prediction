"""Train a small BTC/ETH, one-hour pilot using validation data only for review."""

import copy
import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import joblib
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, mean_absolute_error
from sqlalchemy import text
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from backend.app.core.settings import Settings
from backend.app.db.session import create_database_engine
from src.models.multitask import MultiTaskLSTM
from src.training.baseline_preparation import evaluate_persistence, direction_majority_baseline, volatility_mean_baseline
from src.training.model_artifact import save_model_artifact
from src.training.paired_dataset import build_paired_dataset


def metrics(split, returns, direction, volatility):
    return {"return_mae": float(mean_absolute_error(split.returns, returns)),
            "price_mae": float(mean_absolute_error(split.price, split.current_price * (1 + returns))),
            "direction_accuracy": float(accuracy_score(split.direction, direction)),
            "balanced_accuracy": float(balanced_accuracy_score(split.direction, direction)),
            "direction_f1": float(f1_score(split.direction, direction, zero_division=0)),
            "volatility_mae": float(mean_absolute_error(split.volatility, volatility))}


def main():
    parser = argparse.ArgumentParser(description="Train single-coin baselines on a fixed chronological split.")
    parser.add_argument("--target", choices=["BTCUSDT", "ETHUSDT", "BNBUSDT"], default="BTCUSDT")
    parser.add_argument("--partner", choices=["BTCUSDT", "ETHUSDT", "BNBUSDT"], default="ETHUSDT")
    parser.add_argument("--horizon", type=int, choices=[1, 4], default=1)
    args = parser.parse_args()
    if args.target == args.partner:
        parser.error("Target and partner must be different.")
    np.random.seed(42)
    torch.manual_seed(42)
    torch.set_num_threads(2)
    engine = create_database_engine(Settings.from_environment().database_url)
    query = text("""SELECT a.symbol, c.open_time, c.open, c.high, c.low, c.close, c.volume, c.is_closed
        FROM market_candles c JOIN assets a ON a.id=c.asset_id
        WHERE c.interval='1h' AND c.is_closed=true AND a.symbol IN (:target, :partner)
        ORDER BY a.symbol, c.open_time""")
    with engine.connect() as connection:
        frame = pd.read_sql(query, connection, params={"target": args.target, "partner": args.partner})
    dataset = build_paired_dataset(frame, args.target, args.partner, horizon=args.horizon)
    train, validation = dataset["splits"]["train"], dataset["splits"]["validation"]
    report = {"scope": f"{args.target} {args.horizon}-hour single-coin baselines; {args.partner} used only for aligned sample selection; validation only",
              "counts": {"train": len(train.single), "validation": len(validation.single)},
              "persistence": evaluate_persistence(validation),
              "majority_direction": direction_majority_baseline(train, validation),
              "mean_volatility": volatility_mean_baseline(train, validation)}
    return_index = dataset["feature_names"].index("returns")
    raw_returns = validation.single[:, -12:, return_index] * dataset["scaler"]["scale"][0][return_index] + dataset["scaler"]["mean"][0][return_index]
    moving_average = raw_returns.mean(axis=1) * args.horizon
    report["moving_average_return"] = {"return_mae": float(mean_absolute_error(validation.returns, moving_average)),
                                       "window_hours": 12, "method": "mean hourly return times horizon"}

    start = time.perf_counter()
    train_x, val_x = train.single.reshape(len(train.single), -1), validation.single.reshape(len(validation.single), -1)
    return_model = HistGradientBoostingRegressor(max_iter=30, max_leaf_nodes=15, random_state=42).fit(train_x, train.returns)
    volatility_model = HistGradientBoostingRegressor(max_iter=30, max_leaf_nodes=15, random_state=42).fit(train_x, train.volatility)
    classifier = HistGradientBoostingClassifier(max_iter=30, max_leaf_nodes=15, random_state=42) if len(np.unique(train.direction)) > 1 else DummyClassifier(strategy="most_frequent")
    classifier.fit(train_x, train.direction)
    report["gradient_boosting"] = metrics(validation, return_model.predict(val_x), classifier.predict(val_x), np.maximum(volatility_model.predict(val_x), 0))
    report["gradient_boosting"]["training_seconds"] = round(time.perf_counter() - start, 2)
    print("Gradient boosting pilot complete", flush=True)

    start = time.perf_counter()
    return_mean, return_std = float(train.returns.mean()), max(float(train.returns.std()), 1e-8)
    vol_scale = max(float(train.volatility.mean()), 1e-8)
    inputs = torch.tensor(train.single, dtype=torch.float32)
    targets = torch.tensor(np.column_stack(((train.returns-return_mean)/return_std, train.direction, train.volatility/vol_scale)), dtype=torch.float32)
    loader = DataLoader(TensorDataset(inputs, targets), batch_size=128, shuffle=True, generator=torch.Generator().manual_seed(42))
    model = MultiTaskLSTM(input_dim=train.single.shape[-1], hidden_dim=16)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
    val_input = torch.tensor(validation.single, dtype=torch.float32)
    val_return = torch.tensor((validation.returns-return_mean)/return_std, dtype=torch.float32)
    val_direction = torch.tensor(validation.direction, dtype=torch.float32)
    val_vol = torch.tensor(validation.volatility/vol_scale, dtype=torch.float32)
    best_loss, best_state, best_epoch = float("inf"), None, 0
    for epoch in range(1, 6):
        model.train()
        for batch_x, batch_y in loader:
            out = model(batch_x)
            loss = nn.functional.mse_loss(out["price"], batch_y[:, 0]) + nn.functional.binary_cross_entropy(out["direction"], batch_y[:, 1]) + nn.functional.mse_loss(nn.functional.softplus(out["volatility"]), batch_y[:, 2])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            out = model(val_input)
            val_loss = (nn.functional.mse_loss(out["price"], val_return) + nn.functional.binary_cross_entropy(out["direction"], val_direction) + nn.functional.mse_loss(nn.functional.softplus(out["volatility"]), val_vol)).item()
        print(f"LSTM epoch {epoch}/5 validation loss {val_loss:.4f}", flush=True)
        if val_loss < best_loss:
            best_loss, best_state, best_epoch = val_loss, copy.deepcopy(model.state_dict()), epoch
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        out = model(val_input)
        predicted_return = out["price"].numpy() * return_std + return_mean
        predicted_direction = (out["direction"].numpy() >= .5).astype(int)
        predicted_volatility = nn.functional.softplus(out["volatility"]).numpy() * vol_scale
    report["single_coin_lstm"] = metrics(validation, predicted_return, predicted_direction, predicted_volatility)
    report["single_coin_lstm"].update(training_seconds=round(time.perf_counter() - start, 2), best_epoch=best_epoch)
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    output = Path("results/pilots") / run_id
    output.mkdir(parents=True, exist_ok=False)
    metadata = {key: dataset[key] for key in ("feature_names", "relationship_names", "scaler", "sequence_length", "correlation_window", "horizon", "target_symbol", "partner_symbol")}
    metadata.update(model_type="single_coin_multitask_lstm", model_version=run_id,
                    training_period={"first_origin": str(train.timestamps[0]), "last_label": str(train.target_timestamps[-1])},
                    data_source="Binance PostgreSQL", metrics=report["single_coin_lstm"],
                    model_parameters={"input_dim": train.single.shape[-1], "hidden_dim": 16, "return_mean": return_mean, "return_std": return_std, "volatility_scale": vol_scale})
    save_model_artifact(output / "single_coin_lstm.pt", model, metadata)
    boosting_metadata = dict(metadata, model_type="gradient_boosting", metrics=report["gradient_boosting"],
                             model_parameters={"max_iter": 30, "max_leaf_nodes": 15, "seed": 42})
    joblib.dump({"return_model": return_model, "direction_model": classifier,
                 "volatility_model": volatility_model, "metadata": boosting_metadata}, output / "gradient_boosting.joblib")
    (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    print(f"Saved pilot to {output}", flush=True)


if __name__ == "__main__":
    main()
