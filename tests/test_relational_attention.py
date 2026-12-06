import torch

from src.models.relational_attention import CorrelationAwareRelationalAttention


def test_relational_attention_outputs_context_and_normalized_weights():
    model = CorrelationAwareRelationalAttention(hidden_dim=6, num_coins=3)
    coin_features = torch.randn(2, 3, 6)
    corr = torch.tensor([
        [1.0, 0.6, -0.2],
        [0.6, 1.0, 0.3],
        [-0.2, 0.3, 1.0],
    ])

    context, weights = model(coin_features, corr)

    assert context.shape == (2, 3, 6)
    assert weights.shape == (2, 3, 3)
    assert torch.allclose(weights.sum(dim=-1), torch.ones(2, 3), atol=1e-5)
    assert torch.isfinite(weights).all()
    assert torch.isfinite(context).all()
