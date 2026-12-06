from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
import torch
import torch.nn as nn


def train_single_task_epoch(
    model: nn.Module,
    x: torch.Tensor,
    y: torch.Tensor,
    lr: float = 1e-3,
    task: str = "price",
) -> float:
    model.train()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    if task == "direction":
        criterion = nn.BCELoss()
        y_target = y.float()
        preds = model(x)
        loss = criterion(preds, y_target)
    else:
        criterion = nn.MSELoss()
        y_target = y.float()
        preds = model(x)
        loss = criterion(preds, y_target)

    optimizer.zero_grad()
    loss.backward()
    optimizer.step()

    return float(loss.detach().cpu().item())


class Trainer:
    """Lightweight training wrapper for the baseline experiments."""

    def __init__(self, model: nn.Module, lr: float = 1e-3, task: str = "price") -> None:
        self.model = model
        self.lr = lr
        self.task = task
        self.optimizer = torch.optim.Adam(model.parameters(), lr=lr)
        self.criterion = nn.BCELoss() if task == "direction" else nn.MSELoss()

    def train_step(self, x: torch.Tensor, y: torch.Tensor) -> float:
        self.model.train()
        self.optimizer.zero_grad()

        preds = self.model(x)
        target = y.float()
        if self.task == "direction":
            target = target.clamp(0.0, 1.0)
        loss = self.criterion(preds, target)
        loss.backward()
        self.optimizer.step()

        return float(loss.detach().cpu().item())
