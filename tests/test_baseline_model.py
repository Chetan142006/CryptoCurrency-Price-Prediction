import torch

from src.models.baseline import SingleTaskLSTM


def test_single_task_lstm_price_output_shape_and_values_are_finite():
    model = SingleTaskLSTM(input_dim=4, hidden_dim=8, task="price")
    x = torch.randn(3, 12, 4)
    output = model(x)

    assert output.shape == (3,)
    assert torch.isfinite(output).all()


def test_single_task_lstm_direction_output_is_probability_like():
    model = SingleTaskLSTM(input_dim=4, hidden_dim=8, task="direction")
    x = torch.randn(2, 8, 4)
    output = model(x)

    assert output.shape == (2,)
    assert torch.all((output >= 0.0) & (output <= 1.0))
    assert torch.isfinite(output).all()


def test_single_task_lstm_volatility_output_is_scalar_vector():
    model = SingleTaskLSTM(input_dim=5, hidden_dim=12, task="volatility")
    x = torch.randn(5, 10, 5)
    output = model(x)

    assert output.shape == (5,)
    assert torch.isfinite(output).all()
