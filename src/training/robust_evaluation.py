"""Chronological evaluation helpers for the existing single and pair models."""

import copy

import numpy as np
import torch
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, precision_score, recall_score, r2_score
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from src.models.multitask import MultiTaskLSTM
from src.models.pairwise_multitask import PairwiseMultiTaskModel


def evaluate(split, returns, direction, volatility):
    """Report errors and classification metrics for one matched sample set."""
    price_prediction = split.current_price * (1 + returns)
    report = {}
    for name, actual, prediction in (("return", split.returns, returns), ("price", split.price, price_prediction), ("volatility", split.volatility, volatility)):
        error = np.asarray(prediction) - np.asarray(actual)
        report[name] = {"mae": float(np.mean(np.abs(error))), "rmse": float(np.sqrt(np.mean(error ** 2))),
                        "r2": float(r2_score(actual, prediction)) if np.var(actual) > 0 else None}
    report["direction"] = {"accuracy": float(accuracy_score(split.direction, direction)),
                           "balanced_accuracy": float(balanced_accuracy_score(split.direction, direction)),
                           "precision": float(precision_score(split.direction, direction, zero_division=0)),
                           "recall": float(recall_score(split.direction, direction, zero_division=0)),
                           "f1": float(f1_score(split.direction, direction, zero_division=0))}
    return report


def train_and_evaluate(train, validation, variant, epochs=5):
    """Train on one fold and score its next interval; no test data is used."""
    torch.manual_seed(42)
    paired = variant != "single"
    with_relationship = variant == "pair_with_relationship"
    model = PairwiseMultiTaskModel(train.pair.shape[-1], train.relationship.shape[-1]) if paired else MultiTaskLSTM(train.single.shape[-1], hidden_dim=16)
    optimizer = torch.optim.Adam(model.parameters(), lr=.001)
    mean, std = float(train.returns.mean()), max(float(train.returns.std()), 1e-8)
    vol_scale = max(float(train.volatility.mean()), 1e-8)
    target = torch.tensor(np.column_stack(((train.returns - mean) / std, train.direction, train.volatility / vol_scale)), dtype=torch.float32)
    x = torch.tensor(train.pair if paired else train.single, dtype=torch.float32)
    rel = torch.tensor(train.relationship if with_relationship else np.zeros_like(train.relationship), dtype=torch.float32)
    loader = DataLoader(TensorDataset(x, rel, target), batch_size=128, shuffle=True, generator=torch.Generator().manual_seed(42))
    for _ in range(epochs):
        model.train()
        for batch_x, batch_rel, batch_y in loader:
            result = model(batch_x, batch_rel) if paired else model(batch_x)
            predicted_return = result["return"] if paired else result["price"]
            direction_loss = nn.functional.binary_cross_entropy_with_logits(result["direction"], batch_y[:, 1]) if paired else nn.functional.binary_cross_entropy(result["direction"], batch_y[:, 1])
            loss = nn.functional.mse_loss(predicted_return, batch_y[:, 0]) + direction_loss + nn.functional.mse_loss(nn.functional.softplus(result["volatility"]), batch_y[:, 2])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
    model.eval()
    with torch.no_grad():
        val_x = torch.tensor(validation.pair if paired else validation.single, dtype=torch.float32)
        val_rel = torch.tensor(validation.relationship if with_relationship else np.zeros_like(validation.relationship), dtype=torch.float32)
        result = model(val_x, val_rel) if paired else model(val_x)
        returns = (result["return"] if paired else result["price"]).numpy() * std + mean
        probability = torch.sigmoid(result["direction"]) if paired else result["direction"]
        direction = (probability.numpy() >= .5).astype(int)
        volatility = nn.functional.softplus(result["volatility"]).numpy() * vol_scale
    return evaluate(validation, returns, direction, volatility)


def evaluate_saved_model(split, artifact):
    """Evaluate a fixed, previously validation-selected artifact on a later split."""
    metadata, params = artifact["metadata"], artifact["metadata"]["model_parameters"]
    paired = metadata["model_type"] != "single"
    model = PairwiseMultiTaskModel(params["input_dim"], params["relation_dim"], params["hidden_dim"]) if paired else MultiTaskLSTM(params["input_dim"], hidden_dim=params["hidden_dim"])
    model.load_state_dict(artifact["model_state_dict"])
    model.eval()
    with torch.no_grad():
        x = torch.tensor(split.pair if paired else split.single, dtype=torch.float32)
        relation = torch.tensor(split.relationship if params["include_relationship"] else np.zeros_like(split.relationship), dtype=torch.float32)
        result = model(x, relation) if paired else model(x)
        returns = (result["return"] if paired else result["price"]).numpy() * params["return_std"] + params["return_mean"]
        probability = torch.sigmoid(result["direction"]) if paired else result["direction"]
        volatility = nn.functional.softplus(result["volatility"]).numpy() * params["volatility_scale"]
    return evaluate(split, returns, (probability.numpy() >= .5).astype(int), volatility)
