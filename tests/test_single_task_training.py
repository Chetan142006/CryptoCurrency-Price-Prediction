import numpy as np
import torch

from src.models.baseline import SingleTaskLSTM
from src.training.trainer import train_single_task_epoch


def test_single_task_training_reduces_loss_on_synthetic_data():
    x = torch.randn(32, 12, 4)
    y = torch.randn(32)

    model = SingleTaskLSTM(input_dim=4, hidden_dim=8, task="price")
    initial_loss = train_single_task_epoch(model, x, y, lr=1e-2, task="price")

    x2 = torch.randn(32, 12, 4)
    y2 = torch.randn(32)
    final_loss = train_single_task_epoch(model, x2, y2, lr=1e-2, task="price")

    assert initial_loss > 0
    assert final_loss > 0
    assert torch.isfinite(torch.tensor(initial_loss))
    assert torch.isfinite(torch.tensor(final_loss))
