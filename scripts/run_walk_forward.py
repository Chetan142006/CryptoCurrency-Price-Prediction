"""Evaluate all directed pairs on three expanding folds and the final holdout."""

import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sqlalchemy import text

from backend.app.core.settings import Settings
from backend.app.db.session import create_database_engine
from src.training.model_artifact import load_model_artifact
from src.training.paired_dataset import build_paired_dataset
from src.training.robust_evaluation import evaluate, evaluate_saved_model, train_and_evaluate


def main():
    torch.set_num_threads(2)
    engine = create_database_engine(Settings.from_environment().database_url)
    query = text("""SELECT a.symbol,c.open_time,c.open,c.high,c.low,c.close,c.volume,c.is_closed
        FROM market_candles c JOIN assets a ON a.id=c.asset_id
        WHERE c.interval='1h' AND c.is_closed=true AND a.symbol IN ('BTCUSDT','ETHUSDT','BNBUSDT')
        ORDER BY a.symbol,c.open_time""")
    with engine.connect() as connection:
        data = pd.read_sql(query, connection)
    data["open_time"] = pd.to_datetime(data["open_time"], utc=True)
    times = sorted(data.open_time.unique())
    if len(times) < 1000:
        raise ValueError("At least 1000 aligned hourly candles are required.")
    reports = []
    for target in ("BTCUSDT", "ETHUSDT", "BNBUSDT"):
        for partner in ("BTCUSDT", "ETHUSDT", "BNBUSDT"):
            if target == partner:
                continue
            for horizon in (1, 4):
                result = {"target": target, "partner": partner, "horizon": horizon, "folds": []}
                for fraction in (.60, .72, .84):
                    prefix_end = times[int(len(times) * fraction) - 1]
                    fold = build_paired_dataset(data[data.open_time <= prefix_end], target, partner, horizon)
                    train, val = fold["splits"]["train"], fold["splits"]["validation"]
                    baseline = evaluate(val, np.zeros(len(val.returns)), np.zeros(len(val.returns), dtype=int), np.full(len(val.returns), train.volatility.mean()))
                    single = train_and_evaluate(train, val, "single")
                    pair = train_and_evaluate(train, val, "pair_with_relationship")
                    result["folds"].append({"train_last_label": str(train.target_timestamps[-1]),
                                            "validation_first_origin": str(val.timestamps[0]),
                                            "validation_last_label": str(val.target_timestamps[-1]),
                                            "samples": len(val.single), "persistence_down_mean_volatility": baseline,
                                            "single": single, "pair": pair})
                full = build_paired_dataset(data, target, partner, horizon)
                test = full["splits"]["test"]
                matching = []
                for path in Path("results/pairwise").glob("*/report.json"):
                    saved = json.loads(path.read_text(encoding="utf-8"))
                    if (saved.get("target"), saved.get("partner"), saved.get("horizon")) == (target, partner, horizon):
                        matching.append(path)
                if not matching:
                    raise FileNotFoundError(f"Missing fixed Step 8 artifacts for {target} {partner} {horizon}")
                artifact_dir = max(matching, key=lambda p: p.parent.name).parent
                single_artifact = load_model_artifact(artifact_dir / "single.pt")
                pair_artifact = load_model_artifact(artifact_dir / "pair_with_relationship.pt")
                for artifact in (single_artifact, pair_artifact):
                    if artifact["metadata"]["scaler"] != full["scaler"]:
                        raise ValueError("Data or scaler changed since Step 8; do not evaluate incompatible holdout.")
                result["holdout"] = {"first_origin": str(test.timestamps[0]), "last_label": str(test.target_timestamps[-1]),
                                     "samples": len(test.single), "artifact_directory": str(artifact_dir),
                                     "persistence_down_mean_volatility": evaluate(test, np.zeros(len(test.returns)), np.zeros(len(test.returns), dtype=int), np.full(len(test.returns), full["splits"]["train"].volatility.mean())),
                                     "single": evaluate_saved_model(test, single_artifact),
                                     "pair": evaluate_saved_model(test, pair_artifact)}
                reports.append(result)
                print(f"Completed {target} <- {partner}, {horizon}h", flush=True)
    output = Path("results/evaluation") / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    output.mkdir(parents=True, exist_ok=False)
    report = {"method": "Three expanding-prefix chronological folds; fixed five training epochs; final holdout uses Step 8 validation-selected artifacts. Each fold fits its own scalers.",
              "warning": "Exploratory comparison, one data year, one seed, no statistical significance claim.", "results": reports}
    (output / "walk_forward.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved report to {output / 'walk_forward.json'}", flush=True)


if __name__ == "__main__":
    main()
