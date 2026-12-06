"""Compare direction models on validation only; keep the final test split untouched."""
import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy import text

from backend.app.core.settings import Settings
from backend.app.db.session import create_database_engine
from src.training.paired_dataset import build_paired_dataset


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", default="BTCUSDT")
    parser.add_argument("--partner", default="ETHUSDT")
    parser.add_argument("--horizon", type=int, choices=(1, 4), default=1)
    parser.add_argument("--walk-forward", action="store_true",
                        help="Also compare candidates on three expanding-prefix validation windows")
    args = parser.parse_args()
    if args.target == args.partner:
        parser.error("Target and partner must differ")
    engine = create_database_engine(Settings.from_environment().database_url)
    query = text("""SELECT a.symbol, c.open_time, c.open, c.high, c.low, c.close, c.volume, c.is_closed
        FROM market_candles c JOIN assets a ON a.id=c.asset_id
        WHERE c.interval='1h' AND c.is_closed=true AND a.symbol IN (:target,:partner)
        ORDER BY a.symbol,c.open_time""")
    with engine.connect() as connection:
        frame = pd.read_sql(query, connection, params={"target": args.target, "partner": args.partner})
    engine.dispose()
    data = build_paired_dataset(frame, args.target, args.partner, args.horizon)
    train, validation = data["splits"]["train"], data["splits"]["validation"]

    # Use the last closed observation of each sequence. Scaling inside each
    # sklearn pipeline is fitted on the training split only.
    def score(train_split, validation_split):
        models = {
            "majority_train": DummyClassifier(strategy="most_frequent"),
            "logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=42)),
            "logistic_balanced": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
            "hist_gradient_boosting": HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=15, l2_regularization=1.0, random_state=42),
        }
        scores = {}
        for name, model in models.items():
            model.fit(train_split.single[:, -1, :], train_split.direction)
            pred = model.predict(validation_split.single[:, -1, :])
            scores[name] = {
                "accuracy": float(accuracy_score(validation_split.direction, pred)),
                "balanced_accuracy": float(balanced_accuracy_score(validation_split.direction, pred)),
                "f1_up": float(f1_score(validation_split.direction, pred, zero_division=0)),
            }
        return scores
    report = {
        "scope": "Validation-only exploratory direction comparison. Test split not evaluated.",
        "target": args.target, "partner": args.partner, "horizon": args.horizon,
        "features": data["feature_names"],
        "train_samples": len(train.direction), "validation_samples": len(validation.direction),
        "training_first_origin": str(train.timestamps[0]), "training_last_label": str(train.target_timestamps[-1]),
        "validation_first_origin": str(validation.timestamps[0]), "validation_last_label": str(validation.target_timestamps[-1]),
        "validation_up_fraction": float(np.mean(validation.direction)),
        "metrics": score(train, validation),
        "warning": "Exploratory single validation period; not evidence of generalization or investment performance.",
    }
    if args.walk_forward:
        frame["open_time"] = pd.to_datetime(frame.open_time, utc=True)
        timestamps = sorted(frame.open_time.unique())
        report["walk_forward"] = []
        for fraction in (0.60, 0.72, 0.84):
            cutoff = timestamps[int(len(timestamps) * fraction) - 1]
            fold = build_paired_dataset(frame[frame.open_time <= cutoff], args.target, args.partner, args.horizon)
            fold_train, fold_val = fold["splits"]["train"], fold["splits"]["validation"]
            report["walk_forward"].append({
                "prefix_fraction": fraction,
                "training_last_label": str(fold_train.target_timestamps[-1]),
                "validation_first_origin": str(fold_val.timestamps[0]),
                "validation_last_label": str(fold_val.target_timestamps[-1]),
                "validation_samples": len(fold_val.direction),
                "metrics": score(fold_train, fold_val),
            })
    folder = Path("project_handoff/experiments")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"validation_{datetime.now(UTC):%Y%m%dT%H%M%S%fZ}.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
