from __future__ import annotations

import torch
import torch.nn as nn


class CorrelationAwareRelationalAttention(nn.Module):
    """Lightweight cross-coin attention using learned similarity plus a correlation bias."""

    def __init__(self, hidden_dim: int, num_coins: int, corr_weight: float = 0.5, dropout: float = 0.1) -> None:
        super().__init__()
        self.hidden_dim = hidden_dim
        self.num_coins = num_coins
        self.corr_weight = corr_weight
        self.q_proj = nn.Linear(hidden_dim, hidden_dim)
        self.k_proj = nn.Linear(hidden_dim, hidden_dim)
        self.v_proj = nn.Linear(hidden_dim, hidden_dim)
        self.dropout = nn.Dropout(dropout)

    def forward(self, coin_features: torch.Tensor, correlation_matrix: torch.Tensor):
        if coin_features.dim() != 3:
            raise ValueError(f"Expected coin_features shape (batch, coins, hidden_dim), got {tuple(coin_features.shape)}")

        batch_size, num_coins, hidden_dim = coin_features.shape
        if num_coins != self.num_coins:
            raise ValueError(f"Expected {self.num_coins} coins but got {num_coins}")

        q = self.q_proj(coin_features)
        k = self.k_proj(coin_features)
        v = self.v_proj(coin_features)

        scores = torch.matmul(q, k.transpose(-1, -2)) / (hidden_dim ** 0.5)
        corr_bias = correlation_matrix.to(device=scores.device, dtype=scores.dtype)
        if corr_bias.dim() == 2:
            corr_bias = corr_bias.unsqueeze(0)
        if corr_bias.shape[0] == 1 and batch_size > 1:
            corr_bias = corr_bias.expand(batch_size, -1, -1)
        if corr_bias.shape != (batch_size, num_coins, num_coins):
            raise ValueError(
                "Expected correlation_matrix shape "
                f"({num_coins}, {num_coins}) or ({batch_size}, {num_coins}, {num_coins}), "
                f"got {tuple(corr_bias.shape)}"
            )
        scores = scores + self.corr_weight * corr_bias

        mask = torch.eye(num_coins, device=coin_features.device, dtype=torch.bool)
        scores = scores.masked_fill(mask.unsqueeze(0), float("-inf"))
        weights = torch.softmax(scores, dim=-1)
        weights = weights.masked_fill(mask.unsqueeze(0), 0.0)
        weights = self.dropout(weights)
        weights = weights / weights.sum(dim=-1, keepdim=True).clamp_min(1e-12)
        context = torch.matmul(weights, v)
        return context, weights
