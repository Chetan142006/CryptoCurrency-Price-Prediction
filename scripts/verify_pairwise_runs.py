"""Check the latest twelve pairwise reports and print validation comparisons."""

import json
from pathlib import Path

from src.training.model_artifact import load_model_artifact


def main():
    reports = sorted(Path("results/pairwise").glob("*/report.json"))[-12:]
    expected = {(target, partner, horizon) for target in ("BTCUSDT", "ETHUSDT", "BNBUSDT")
                for partner in ("BTCUSDT", "ETHUSDT", "BNBUSDT") if target != partner for horizon in (1, 4)}
    found = set()
    print("target partner horizon single_accuracy pair_accuracy single_return_mae pair_return_mae single_vol_mae pair_vol_mae")
    for path in reports:
        report = json.loads(path.read_text(encoding="utf-8"))
        key = (report["target"], report["partner"], report["horizon"])
        if key in found:
            raise ValueError(f"Duplicate run: {key}")
        found.add(key)
        for name in ("single", "pair_without_relationship", "pair_with_relationship"):
            metadata = load_model_artifact(path.parent / f"{name}.pt")["metadata"]
            if (metadata["target_symbol"], metadata["partner_symbol"], metadata["horizon"], metadata["model_type"]) != (*key, name):
                raise ValueError(f"Artifact metadata mismatch: {path.parent / name}")
        single, pair = report["models"]["single"], report["models"]["pair_with_relationship"]
        print(*key, f"{single['direction_accuracy']:.4f}", f"{pair['direction_accuracy']:.4f}",
              f"{single['return_mae']:.6f}", f"{pair['return_mae']:.6f}",
              f"{single['volatility_mae']:.6f}", f"{pair['volatility_mae']:.6f}")
    if found != expected:
        raise ValueError(f"Missing or unexpected runs: {found ^ expected}")
    print("Verified 12 comparisons and 36 model artifacts.")


if __name__ == "__main__":
    main()
