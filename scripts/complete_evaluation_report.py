"""Add fixed Step 7 gradient-boosting models to the saved holdout report."""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sqlalchemy import text

from backend.app.core.settings import Settings
from backend.app.db.session import create_database_engine
from src.training.paired_dataset import build_paired_dataset
from src.training.robust_evaluation import evaluate


def main():
    paths = sorted(Path("results/evaluation").glob("*/walk_forward.json"))
    if not paths:
        raise FileNotFoundError("Run walk-forward evaluation first.")
    report_path = paths[-1]
    report = json.loads(report_path.read_text(encoding="utf-8"))
    engine = create_database_engine(Settings.from_environment().database_url)
    query = text("""SELECT a.symbol,c.open_time,c.open,c.high,c.low,c.close,c.volume,c.is_closed
        FROM market_candles c JOIN assets a ON a.id=c.asset_id
        WHERE c.interval='1h' AND c.is_closed=true AND a.symbol IN ('BTCUSDT','ETHUSDT','BNBUSDT')
        ORDER BY a.symbol,c.open_time""")
    with engine.connect() as connection:
        frame = pd.read_sql(query, connection)
    for item in report["results"]:
        target, partner, horizon = item["target"], item["partner"], item["horizon"]
        dataset = build_paired_dataset(frame, target, partner, horizon)
        test = dataset["splits"]["test"]
        candidates = []
        for path in Path("results/pilots").glob("*/gradient_boosting.joblib"):
            artifact = joblib.load(path)  # Only project-created, locally trusted artifacts.
            metadata = artifact["metadata"]
            if metadata["model_type"] == "gradient_boosting" and metadata["target_symbol"] == target and metadata["horizon"] == horizon:
                if metadata["scaler"]["mean"][0] == dataset["scaler"]["mean"][0] and metadata["scaler"]["scale"][0] == dataset["scaler"]["scale"][0]:
                    candidates.append(path)
        if not candidates:
            raise ValueError(f"No compatible fixed gradient-boosting artifact for {target}, {horizon}h")
        path = max(candidates, key=lambda entry: entry.parent.name)
        model = joblib.load(path)
        inputs = test.single.reshape(len(test.single), -1)
        item["holdout"]["gradient_boosting"] = evaluate(test, model["return_model"].predict(inputs), model["direction_model"].predict(inputs), np.maximum(model["volatility_model"].predict(inputs), 0))
        item["holdout"]["gradient_boosting_artifact"] = str(path)
    output = report_path.parent / "complete_evaluation.json"
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite {output}")
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved complete report to {output}")


if __name__ == "__main__":
    main()
