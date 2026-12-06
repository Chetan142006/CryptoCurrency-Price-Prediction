"""Add fixed no-relationship model holdout scores to a new report."""
import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import torch
from sqlalchemy import text

from backend.app.core.settings import Settings
from backend.app.db.session import create_database_engine
from src.training.model_artifact import load_model_artifact
from src.training.paired_dataset import build_paired_dataset
from src.training.robust_evaluation import evaluate_saved_model


def main():
    torch.set_num_threads(2)
    reports = sorted(Path("results/evaluation").glob("*/complete_evaluation.json"))
    if not reports:
        raise FileNotFoundError("No completed holdout report found.")
    source = reports[-1]
    report = json.loads(source.read_text(encoding="utf-8"))
    engine = create_database_engine(Settings.from_environment().database_url)
    query = text("""SELECT a.symbol,c.open_time,c.open,c.high,c.low,c.close,c.volume,c.is_closed
        FROM market_candles c JOIN assets a ON a.id=c.asset_id
        WHERE c.interval='1h' AND c.is_closed=true AND a.symbol IN ('BTCUSDT','ETHUSDT','BNBUSDT')
        ORDER BY a.symbol,c.open_time""")
    with engine.connect() as connection:
        frame = pd.read_sql(query, connection)
    frame["open_time"] = pd.to_datetime(frame.open_time, utc=True)
    for row in report["results"]:
        holdout = row["holdout"]
        end = pd.Timestamp(holdout["last_label"])
        artifact = load_model_artifact(Path(holdout["artifact_directory"]) / "pair_without_relationship.pt")
        metadata = artifact["metadata"]
        if (metadata["target_symbol"], metadata["partner_symbol"], metadata["horizon"], metadata["model_type"]) != (
                row["target"], row["partner"], row["horizon"], "pair_without_relationship"):
            raise ValueError("No-relationship artifact does not match report.")
        dataset = build_paired_dataset(frame[frame.open_time <= end], row["target"], row["partner"],
                                       row["horizon"], metadata["sequence_length"], metadata["correlation_window"])
        test = dataset["splits"]["test"]
        if (dataset["scaler"] != metadata["scaler"] or len(test.single) != holdout["samples"]
                or pd.Timestamp(test.timestamps[0]) != pd.Timestamp(holdout["first_origin"])
                or pd.Timestamp(test.target_timestamps[-1]) != end):
            raise ValueError("Original scaler or holdout boundary cannot be reproduced; refusing comparison.")
        holdout["pair_without_relationship"] = evaluate_saved_model(test, artifact)
        print(f"Verified {row['target']} / {row['partner']} {row['horizon']}h", flush=True)
    output = Path("results/evaluation") / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    output.mkdir(parents=True, exist_ok=False)
    report["method"] += " No-relationship model scored on the same reconstructed holdout."
    (output / "complete_evaluation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved {output / 'complete_evaluation.json'}", flush=True)
    engine.dispose()


if __name__ == "__main__":
    main()
