"""Two-coin model with a learnable target/partner gate."""

import torch
from torch import nn


class PairwiseMultiTaskModel(nn.Module):
    """Preserve target history while gating partner context using relationship features."""

    def __init__(self, input_dim: int, relation_dim: int, hidden_dim: int = 16):
        super().__init__()
        self.encoder = nn.LSTM(input_dim, hidden_dim, batch_first=True)
        self.gate = nn.Sequential(nn.Linear(hidden_dim * 2 + relation_dim, hidden_dim), nn.Sigmoid())
        self.heads = nn.Sequential(nn.Linear(hidden_dim * 2 + relation_dim, hidden_dim), nn.ReLU(), nn.Linear(hidden_dim, 3))

    def forward(self, pair: torch.Tensor, relationship: torch.Tensor) -> dict[str, torch.Tensor]:
        if pair.ndim != 4 or pair.shape[1] != 2:
            raise ValueError("pair must have shape (batch, 2, sequence, features)")
        batch, _, length, features = pair.shape
        encoded, _ = self.encoder(pair.reshape(batch * 2, length, features))
        target, partner = encoded[:, -1, :].reshape(batch, 2, -1).unbind(dim=1)
        context = torch.cat([target, partner, relationship], dim=1)
        gate = self.gate(context)
        output = self.heads(torch.cat([target, gate * partner, relationship], dim=1))
        return {"return": output[:, 0], "direction": output[:, 1], "volatility": output[:, 2], "gate": gate}
