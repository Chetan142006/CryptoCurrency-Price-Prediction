from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import torch


def load_checkpoint(path: str | Path, device: str = "cpu") -> Dict[str, Any]:
    """Load a checkpoint created by ExperimentRunner with an explicit device."""
    checkpoint_path = Path(path)
    if not checkpoint_path.is_file():
        raise FileNotFoundError(f"Checkpoint does not exist: {checkpoint_path}")
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=False)
    if not isinstance(checkpoint, dict) or "model_state_dict" not in checkpoint:
        raise ValueError(f"Invalid experiment checkpoint: {checkpoint_path}")
    return checkpoint
