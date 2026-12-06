from __future__ import annotations

from typing import Literal

import torch
import torch.nn as nn

TaskType = Literal["price", "direction", "volatility"]


class SingleTaskLSTM(nn.Module):
    """A minimal single-target LSTM baseline designed for price, direction, or volatility forecasting."""

    def __init__(
        self,
        input_dim: int,
        hidden_dim: int = 32,
        num_layers: int = 1,
        dropout: float = 0.1,
        task: TaskType = "price",
    ) -> None:
        super().__init__()
        self.task = task
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.output_head = nn.Sequential(
            nn.Linear(hidden_dim, max(hidden_dim // 2, 1)),
            nn.ReLU(),
            nn.Linear(max(hidden_dim // 2, 1), 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if x.dim() != 3:
            raise ValueError(f"Expected input shape (batch, seq_len, features), got {tuple(x.shape)}")

        lstm_out, _ = self.lstm(x)
        last_hidden = lstm_out[:, -1, :]
        output = self.output_head(last_hidden).squeeze(-1)

        if self.task == "direction":
            return torch.sigmoid(output)

        return output
