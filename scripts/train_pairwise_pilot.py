"""Train a pairwise pilot and compare to its matched single-coin baseline."""

import argparse
import copy
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sqlalchemy import text
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from backend.app.core.settings import Settings
from backend.app.db.session import create_database_engine
from scripts.train_baseline_pilot import metrics
from src.models.multitask import MultiTaskLSTM
from src.models.pairwise_multitask import PairwiseMultiTaskModel
from src.training.model_artifact import save_model_artifact
from src.training.paired_dataset import build_paired_dataset


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", default="BTCUSDT")
    parser.add_argument("--partner", default="ETHUSDT")
    parser.add_argument("--horizon", type=int, choices=[1, 4], default=1)
    parser.add_argument("--single-only", action="store_true", help="Train only the single-coin model.")
    args = parser.parse_args()
    torch.manual_seed(42)
    np.random.seed(42)
    torch.set_num_threads(2)
    engine = create_database_engine(Settings.from_environment().database_url)
    query = text("""SELECT a.symbol,c.open_time,c.open,c.high,c.low,c.close,c.volume,c.is_closed
        FROM market_candles c JOIN assets a ON a.id=c.asset_id
        WHERE c.interval='1h' AND c.is_closed=true AND a.symbol IN (:target,:partner)
        ORDER BY a.symbol,c.open_time""")
    with engine.connect() as connection:
        frame = pd.read_sql(query, connection, params={"target": args.target, "partner": args.partner})
    dataset = build_paired_dataset(frame, args.target, args.partner, horizon=args.horizon)
    train, validation = dataset["splits"]["train"], dataset["splits"]["validation"]
    return_mean, return_std = float(train.returns.mean()), max(float(train.returns.std()), 1e-8)
    volatility_scale = max(float(train.volatility.mean()), 1e-8)
    train_y = torch.tensor(np.column_stack(((train.returns-return_mean)/return_std, train.direction, train.volatility/volatility_scale)), dtype=torch.float32)
    validation_y = torch.tensor(np.column_stack(((validation.returns-return_mean)/return_std, validation.direction, validation.volatility/volatility_scale)), dtype=torch.float32)
    output = Path("results/pairwise") / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    output.mkdir(parents=True, exist_ok=False)
    report = {"target": args.target, "partner": args.partner, "horizon": args.horizon,
              "train_samples": len(train.single), "validation_samples": len(validation.single),
              "training_origins": [str(train.timestamps[0]), str(train.timestamps[-1])],
              "validation_origins": [str(validation.timestamps[0]), str(validation.timestamps[-1])],
              "validation_last_label": str(validation.target_timestamps[-1]),
              "seed": 42, "epochs": 64,
              "evaluation": "validation only; test set untouched", "models": {}}

    variants = ("single",) if args.single_only else ("single", "pair_without_relationship", "pair_with_relationship")
    for variant in variants:
        torch.manual_seed(42)
        paired = variant != "single"
        include_relationship = variant == "pair_with_relationship"
        model = PairwiseMultiTaskModel(train.pair.shape[-1], train.relationship.shape[-1]) if paired else MultiTaskLSTM(train.single.shape[-1], hidden_dim=16)
        optimizer = torch.optim.Adam(model.parameters(), lr=.001)
        x = torch.tensor(train.pair if paired else train.single, dtype=torch.float32)
        relation = torch.tensor(train.relationship if include_relationship else np.zeros_like(train.relationship), dtype=torch.float32)
        loader = DataLoader(TensorDataset(x, relation, train_y), batch_size=128, shuffle=True, generator=torch.Generator().manual_seed(42))
        val_x = torch.tensor(validation.pair if paired else validation.single, dtype=torch.float32)
        val_rel = torch.tensor(validation.relationship if include_relationship else np.zeros_like(validation.relationship), dtype=torch.float32)
        best_loss, best_state, best_epoch = float("inf"), None, 0
        started = time.perf_counter()
        for epoch in range(1, 65):
            model.train()
            for bx, br, by in loader:
                result = model(bx, br) if paired else model(bx)
                predicted_return = result["return"] if paired else result["price"]
                direction_loss = nn.functional.binary_cross_entropy_with_logits(result["direction"], by[:, 1]) if paired else nn.functional.binary_cross_entropy(result["direction"], by[:, 1])
                loss = nn.functional.mse_loss(predicted_return, by[:, 0]) + direction_loss + nn.functional.mse_loss(nn.functional.softplus(result["volatility"]), by[:, 2])
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
            model.eval()
            with torch.no_grad():
                result = model(val_x, val_rel) if paired else model(val_x)
                predicted_return = result["return"] if paired else result["price"]
                direction_loss = nn.functional.binary_cross_entropy_with_logits(result["direction"], validation_y[:, 1]) if paired else nn.functional.binary_cross_entropy(result["direction"], validation_y[:, 1])
                val_loss = (nn.functional.mse_loss(predicted_return, validation_y[:, 0]) + direction_loss + nn.functional.mse_loss(nn.functional.softplus(result["volatility"]), validation_y[:, 2])).item()
            if val_loss < best_loss:
                best_loss, best_state, best_epoch = val_loss, copy.deepcopy(model.state_dict()), epoch
        model.load_state_dict(best_state)
        model.eval()
        with torch.no_grad():
            result = model(val_x, val_rel) if paired else model(val_x)
            returns = (result["return"] if paired else result["price"]).numpy() * return_std + return_mean
            probability = torch.sigmoid(result["direction"]) if paired else result["direction"]
            direction = (probability.numpy() >= .5).astype(int)
            volatility = nn.functional.softplus(result["volatility"]).numpy() * volatility_scale
        scores = metrics(validation, returns, direction, volatility)
        scores.update(best_epoch=best_epoch, training_seconds=round(time.perf_counter()-started, 2))
        report["models"][variant] = scores
        metadata = {key: dataset[key] for key in ("feature_names", "relationship_names", "scaler", "sequence_length", "correlation_window", "horizon", "target_symbol", "partner_symbol")}
        metadata.update(model_type=variant, model_version=output.name, data_source="Binance PostgreSQL", metrics=scores,
                        training_period={"first_origin": str(train.timestamps[0]), "last_label": str(train.target_timestamps[-1])},
                        model_parameters={"input_dim": train.single.shape[-1], "relation_dim": train.relationship.shape[-1], "hidden_dim": 16, "return_mean": return_mean, "return_std": return_std, "volatility_scale": volatility_scale, "include_relationship": include_relationship})
        save_model_artifact(output / f"{variant}.pt", model, metadata)
        print(f"{variant}: {scores}", flush=True)
    (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved comparison to {output}", flush=True)


if __name__ == "__main__":
    main()
