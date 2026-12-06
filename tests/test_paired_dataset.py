import numpy as np
import pandas as pd
import pytest
import torch

from src.training.model_artifact import load_model_artifact, save_model_artifact
from src.training.paired_dataset import build_paired_dataset


def market_frame():
    times = pd.date_range("2024-01-01", periods=300, freq="h", tz="UTC")
    frames = []
    for symbol, base in (("BTC", 100.), ("ETH", 40.)):
        close = base + np.arange(300) * .1 + np.sin(np.arange(300) / 4)
        frames.append(pd.DataFrame({"symbol": symbol, "open_time": times, "open": close, "high": close + 1, "low": close - 1, "close": close, "volume": 50 + np.arange(300) % 17}))
    return pd.concat(frames, ignore_index=True)


@pytest.mark.parametrize("horizon", [1, 4])
def test_aligned_splits_and_train_only_scaler(horizon):
    frame = market_frame()
    result = build_paired_dataset(frame, "BTC", "ETH", horizon, 12, 12)
    train = result["splits"]["train"]
    validation = result["splits"]["validation"]
    assert np.array_equal(train.single, train.pair[:, 0])
    assert train.target_timestamps.max() < validation.timestamps.min()
    changed = frame.copy()
    changed.loc[changed.open_time >= pd.Timestamp(result["boundaries"]["train_end"]), "close"] *= 5
    changed_result = build_paired_dataset(changed, "BTC", "ETH", horizon, 12, 12)
    assert result["scaler"] == changed_result["scaler"]
    reverse = build_paired_dataset(frame, "ETH", "BTC", horizon, 12, 12)
    assert np.array_equal(train.timestamps, reverse["splits"]["train"].timestamps)


def test_artifact_round_trip(tmp_path):
    dataset = build_paired_dataset(market_frame(), "BTC", "ETH", 1, 12, 12)
    metadata = {key: dataset[key] for key in ("feature_names", "relationship_names", "scaler", "sequence_length", "correlation_window", "horizon", "target_symbol", "partner_symbol")}
    metadata.update(model_type="test", model_version="v1", training_period={"start": "2024", "end": "2025"}, data_source="test", metrics={}, model_parameters={"input_dim": 2})
    model = torch.nn.Linear(2, 1)
    path = tmp_path / "artifact.pt"
    save_model_artifact(path, model, metadata)
    artifact = load_model_artifact(path)
    restored = torch.nn.Linear(2, 1)
    restored.load_state_dict(artifact["model_state_dict"])
    assert torch.equal(model(torch.ones(1, 2)), restored(torch.ones(1, 2)))
    assert artifact["metadata"]["scaler"] == metadata["scaler"]
