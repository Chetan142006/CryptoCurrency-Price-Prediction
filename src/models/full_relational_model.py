from __future__ import annotations

from typing import Dict, List, Tuple

import torch
import torch.nn as nn

from src.features.rolling_correlation import RollingCorrelationEngine
from src.models.multitask import MultiTaskLSTM
from src.models.relational_attention import CorrelationAwareRelationalAttention


class RelationalMultiTaskModel(nn.Module):
    """Multi-coin multi-task forecasting model with a cross-coin relational attention layer."""

    def __init__(self, input_dim: int, hidden_dim: int = 32, num_coins: int = 4, num_layers: int = 1, dropout: float = 0.1):
        super().__init__()
        self.num_coins = num_coins
        self.shared_encoder = MultiTaskLSTM(input_dim=input_dim, hidden_dim=hidden_dim, num_layers=num_layers, dropout=dropout)
        self.relational_attention = CorrelationAwareRelationalAttention(hidden_dim=hidden_dim, num_coins=num_coins, corr_weight=0.5, dropout=dropout)
        self.price_head = nn.Linear(hidden_dim, 1)
        self.direction_head = nn.Linear(hidden_dim, 1)
        self.volatility_head = nn.Linear(hidden_dim, 1)

    def forward(self, x: torch.Tensor, correlation_matrix: torch.Tensor):
        if x.dim() != 4:
            raise ValueError(f"Expected x shape (batch, coins, seq_len, features), got {tuple(x.shape)}")

        batch_size, num_coins, seq_len, feature_dim = x.shape
        if num_coins != self.num_coins:
            raise ValueError(f"Expected {self.num_coins} coins, got {num_coins}")

        flat = x.reshape(batch_size * num_coins, seq_len, feature_dim)
        encoded = self.shared_encoder.encoder(flat)[0][:, -1, :]
        encoded = encoded.reshape(batch_size, num_coins, -1)

        context, weights = self.relational_attention(encoded, correlation_matrix)
        target_context = context[:, 0, :]

        price = self.price_head(target_context).squeeze(-1)
        direction = torch.sigmoid(self.direction_head(target_context).squeeze(-1))
        volatility = self.volatility_head(target_context).squeeze(-1)

        return {"price": price, "direction": direction, "volatility": volatility, "attention": weights}
