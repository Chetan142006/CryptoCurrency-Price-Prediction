from __future__ import annotations

import torch
import torch.nn as nn


class MultiTaskLSTM(nn.Module):
    """Shared recurrent encoder with separate heads for price, direction, and volatility."""

    def __init__(self, input_dim: int, hidden_dim: int = 32, num_layers: int = 1, dropout: float = 0.1) -> None:
        super().__init__()
        self.encoder = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.price_head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1),
        )
        self.direction_head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1),
        )
        self.volatility_head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1),
        )

    def forward(self, x: torch.Tensor):
        if x.dim() != 3:
            raise ValueError(f"Expected input shape (batch, seq_len, features), got {tuple(x.shape)}")

        out, _ = self.encoder(x)
        last = out[:, -1, :]

        price = self.price_head(last).squeeze(-1)
        direction = torch.sigmoid(self.direction_head(last).squeeze(-1))
        volatility = self.volatility_head(last).squeeze(-1)

        return {
            "price": price,
            "direction": direction,
            "volatility": volatility,
        }
