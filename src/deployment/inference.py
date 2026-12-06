from __future__ import annotations

from pathlib import Path
from typing import Dict

import numpy as np
import torch

from src.models.multitask import MultiTaskLSTM
from src.training.checkpoints import load_checkpoint


class MultiTaskPredictor:
    def __init__(self, checkpoint_path: str | Path, input_dim: int, hidden_dim: int = 16, device: str = "cpu"):
        self.device = torch.device(device)
        checkpoint = load_checkpoint(checkpoint_path, device=device)
        self.model = MultiTaskLSTM(input_dim=input_dim, hidden_dim=hidden_dim).to(self.device)
        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model.eval()

    def predict(self, sequence: np.ndarray) -> Dict[str, float]:
        values = np.asarray(sequence, dtype=np.float32)
        if values.ndim != 2:
            raise ValueError("sequence must have shape (sequence_length, features).")
        with torch.no_grad():
            output = self.model(torch.from_numpy(values[None]).to(self.device))
        return {
            "price": float(output["price"].item()),
            "direction_probability": float(output["direction"].item()),
            "volatility": float(output["volatility"].item()),
        }
