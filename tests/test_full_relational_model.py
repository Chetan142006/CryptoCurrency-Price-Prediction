import torch

from src.models.full_relational_model import RelationalMultiTaskModel


def test_relational_multitask_model_returns_all_heads_and_attention():
    model = RelationalMultiTaskModel(input_dim=4, hidden_dim=8, num_coins=3)
    x = torch.randn(2, 3, 10, 4)
    corr = torch.tensor([
        [1.0, 0.6, -0.2],
        [0.6, 1.0, 0.3],
        [-0.2, 0.3, 1.0],
    ])

    output = model(x, corr)

    assert set(output.keys()) == {"price", "direction", "volatility", "attention"}
    assert output["price"].shape == (2,)
    assert output["direction"].shape == (2,)
    assert output["volatility"].shape == (2,)
    assert output["attention"].shape == (2, 3, 3)
    assert torch.isfinite(output["price"]).all()
    assert torch.isfinite(output["volatility"]).all()
    assert torch.all((output["direction"] >= 0.0) & (output["direction"] <= 1.0))
