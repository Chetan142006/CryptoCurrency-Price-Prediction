import torch

from src.models.pairwise_multitask import PairwiseMultiTaskModel


def test_pairwise_model_uses_target_partner_and_relationship():
    torch.manual_seed(1)
    model = PairwiseMultiTaskModel(input_dim=3, relation_dim=4, hidden_dim=8)
    pair = torch.randn(5, 2, 10, 3, requires_grad=True)
    relation = torch.randn(5, 4, requires_grad=True)
    output = model(pair, relation)
    assert output["return"].shape == (5,)
    assert torch.all((output["gate"] >= 0) & (output["gate"] <= 1))
    (output["return"].sum() + output["direction"].sum() + output["volatility"].sum()).backward()
    assert pair.grad[:, 0].abs().sum() > 0
    assert pair.grad[:, 1].abs().sum() > 0
    assert relation.grad.abs().sum() > 0
