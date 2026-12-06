"""Save and validate the metadata required to reproduce model preprocessing."""

from pathlib import Path

import torch

REQUIRED_METADATA = {"model_type", "model_version", "feature_names", "relationship_names", "scaler", "sequence_length", "correlation_window", "horizon", "target_symbol", "partner_symbol", "training_period", "data_source", "metrics", "model_parameters"}


def save_model_artifact(path: str | Path, model: torch.nn.Module, metadata: dict) -> None:
    """Write model weights and preprocessing metadata as one artifact."""
    missing = REQUIRED_METADATA - metadata.keys()
    if missing:
        raise ValueError(f"Missing artifact metadata: {', '.join(sorted(missing))}")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"model_state_dict": model.state_dict(), "metadata": metadata}, path)


def load_model_artifact(path: str | Path) -> dict:
    """Load a trusted artifact and check that its metadata is complete."""
    artifact = torch.load(Path(path), map_location="cpu", weights_only=True)
    if not isinstance(artifact, dict) or "model_state_dict" not in artifact or not isinstance(artifact.get("metadata"), dict):
        raise ValueError("Invalid model artifact.")
    missing = REQUIRED_METADATA - artifact["metadata"].keys()
    if missing:
        raise ValueError(f"Missing artifact metadata: {', '.join(sorted(missing))}")
    return artifact
