import torch

from src.models.multitask import MultiTaskLSTM


def test_multitask_lstm_outputs_three_task_heads_with_expected_shapes():
    model = MultiTaskLSTM(input_dim=5, hidden_dim=10)
    x = torch.randn(4, 20, 5)
    output = model(x)

    assert set(output.keys()) == {"price", "direction", "volatility"}
    assert output["price"].shape == (4,)
    assert output["direction"].shape == (4,)
    assert output["volatility"].shape == (4,)
    assert torch.all((output["direction"] >= 0.0) & (output["direction"] <= 1.0))
    assert torch.isfinite(output["price"]).all()
    assert torch.isfinite(output["volatility"]).all()
