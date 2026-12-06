from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
import torch

from src.models.baseline import SingleTaskLSTM
from src.models.full_relational_model import RelationalMultiTaskModel
from src.models.multitask import MultiTaskLSTM
from src.training.evaluation import compute_classification_metrics, compute_regression_metrics
from src.training.dataset_builder import DatasetBuilder


class ExperimentRunner:
    """Simple experimental runner for train/validation/test evaluation on a chronological split."""

    def __init__(self, device: Optional[str] = None, checkpoint_dir: Optional[str] = None):
        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        self.checkpoint_dir = Path(checkpoint_dir) if checkpoint_dir else None
        if self.checkpoint_dir:
            self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

    def _save_checkpoint(self, model: torch.nn.Module, name: str, input_dim: int, hidden_dim: int) -> Optional[str]:
        if self.checkpoint_dir is None:
            return None
        path = self.checkpoint_dir / f"{name}.pt"
        torch.save(
            {
                "model_state_dict": model.state_dict(),
                "model": name,
                "input_dim": input_dim,
                "hidden_dim": hidden_dim,
            },
            path,
        )
        return str(path)

    def chronological_split(self, dataset: Dict[str, np.ndarray], train_ratio: float = 0.7, val_ratio: float = 0.15, test_ratio: float = 0.15):
        if not np.isclose(train_ratio + val_ratio + test_ratio, 1.0):
            raise ValueError("Ratios must sum to 1.0")

        n = len(dataset["X"])
        train_end = int(n * train_ratio)
        val_end = int(n * (train_ratio + val_ratio))

        return {
            "train": {key: val[:train_end] for key, val in dataset.items()},
            "val": {key: val[train_end:val_end] for key, val in dataset.items()},
            "test": {key: val[val_end:] for key, val in dataset.items()},
        }

    def _prepare_tensor(self, values: np.ndarray) -> torch.Tensor:
        return torch.tensor(values, dtype=torch.float32).to(self.device)

    @staticmethod
    def _price_target_scaler(values: np.ndarray) -> tuple[float, float]:
        mean = float(np.mean(values))
        std = float(np.std(values))
        return mean, std if std >= 1e-8 else 1.0

    def _target_values(self, split: Dict[str, Dict[str, np.ndarray]], target_key: str):
        if target_key not in split["train"]:
            raise ValueError(f"Dataset is missing target key '{target_key}'.")
        metric_key = "price" if target_key == "y_price" else "return"
        return split["train"][target_key], split["val"][target_key], metric_key

    def run_single_task_price_experiment(self, dataset: Dict[str, np.ndarray], input_dim: int, hidden_dim: int = 32, epochs: int = 5, lr: float = 1e-3, target_key: str = "y_price"):
        split = self.chronological_split(dataset)
        model = SingleTaskLSTM(input_dim=input_dim, hidden_dim=hidden_dim, task="price").to(self.device)
        optimizer = torch.optim.Adam(model.parameters(), lr=lr)
        criterion = torch.nn.MSELoss()
        train_target, val_target, metric_key = self._target_values(split, target_key)
        target_mean, target_std = self._price_target_scaler(train_target)
        train_target_scaled = (train_target - target_mean) / target_std

        for _ in range(epochs):
            model.train()
            x = self._prepare_tensor(split["train"]["X"])
            y = self._prepare_tensor(train_target_scaled)
            optimizer.zero_grad()
            pred = model(x)
            loss = criterion(pred, y)
            loss.backward()
            optimizer.step()

        model.eval()
        with torch.no_grad():
            val_pred = model(self._prepare_tensor(split["val"]["X"]))
            test_pred = model(self._prepare_tensor(split["test"]["X"]))

        metrics = compute_regression_metrics(val_target, val_pred.cpu().numpy() * target_std + target_mean)
        test_metrics = compute_regression_metrics(
            split["test"][target_key],
            test_pred.cpu().numpy() * target_std + target_mean,
        )
        model_name = "single_task_price" if metric_key == "price" else "single_task_return"
        checkpoint_path = self._save_checkpoint(model, model_name, input_dim, hidden_dim)
        return {
            "model": model_name,
            "metrics": metrics,
            "test_metrics": test_metrics,
            "loss": float(loss.item()),
            "checkpoint": checkpoint_path,
        }

    def run_multitask_experiment(self, dataset: Dict[str, np.ndarray], input_dim: int, hidden_dim: int = 32, epochs: int = 5, lr: float = 1e-3, target_key: str = "y_price"):
        split = self.chronological_split(dataset)
        model = MultiTaskLSTM(input_dim=input_dim, hidden_dim=hidden_dim).to(self.device)
        optimizer = torch.optim.Adam(model.parameters(), lr=lr)
        train_target, val_target, metric_key = self._target_values(split, target_key)
        target_mean, target_std = self._price_target_scaler(train_target)
        train_target_scaled = (train_target - target_mean) / target_std

        for _ in range(epochs):
            model.train()
            x = self._prepare_tensor(split["train"]["X"])
            pred = model(x)

            price_loss = torch.nn.MSELoss()(pred["price"], self._prepare_tensor(train_target_scaled))
            direction_loss = torch.nn.BCELoss()(pred["direction"], self._prepare_tensor(split["train"]["y_direction"]))
            volatility_loss = torch.nn.MSELoss()(pred["volatility"], self._prepare_tensor(split["train"]["y_volatility"]))
            loss = price_loss + direction_loss + volatility_loss

            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

        model.eval()
        with torch.no_grad():
            val_pred = model(self._prepare_tensor(split["val"]["X"]))
            test_pred = model(self._prepare_tensor(split["test"]["X"]))
        target_metrics = compute_regression_metrics(val_target, val_pred["price"].cpu().numpy() * target_std + target_mean)
        val_direction_metrics = compute_classification_metrics(split["val"]["y_direction"].astype(int), (val_pred["direction"].cpu().numpy() >= 0.5).astype(int))
        test_target_metrics = compute_regression_metrics(
            split["test"][target_key],
            test_pred["price"].cpu().numpy() * target_std + target_mean,
        )
        test_direction_metrics = compute_classification_metrics(
            split["test"]["y_direction"].astype(int),
            (test_pred["direction"].cpu().numpy() >= 0.5).astype(int),
        )
        checkpoint_path = self._save_checkpoint(model, "multitask", input_dim, hidden_dim)

        return {
            "model": "multitask" if metric_key == "price" else "multitask_return",
            "metrics": {
                metric_key: target_metrics,
                "direction": val_direction_metrics,
            },
            "test_metrics": {
                metric_key: test_target_metrics,
                "direction": test_direction_metrics,
            },
            "loss": float(loss.item()),
            "checkpoint": checkpoint_path,
        }

    def run_relational_experiment(self, dataset: Dict[str, np.ndarray], input_dim: int, hidden_dim: int = 32, epochs: int = 5, lr: float = 1e-3, num_coins: Optional[int] = None, target_key: str = "y_price"):
        split = self.chronological_split(dataset)

        train_x = split["train"].get("X_relational", split["train"]["X"])
        val_x = split["val"].get("X_relational", split["val"]["X"])
        test_x = split["test"].get("X_relational", split["test"]["X"])
        if train_x.ndim == 3:
            train_x = train_x[:, None, :, :]
            val_x = val_x[:, None, :, :]
            test_x = test_x[:, None, :, :]
            num_coins = 1

        if train_x.ndim != 4:
            raise ValueError(f"Expected X shape (batch, coins, seq_len, features), got {tuple(train_x.shape)}")

        if num_coins is None:
            num_coins = train_x.shape[1]
        num_coins = min(num_coins, train_x.shape[1])
        if num_coins == 0:
            raise ValueError("At least one coin is required for the relational model.")

        train_x = train_x[:, :num_coins, :, :]
        val_x = val_x[:, :num_coins, :, :]
        test_x = test_x[:, :num_coins, :, :]

        train_corr = split["train"].get("correlation_matrix")
        val_corr = split["val"].get("correlation_matrix")
        test_corr = split["test"].get("correlation_matrix")
        if train_corr is None or val_corr is None or test_corr is None:
            train_corr = np.tile(np.eye(num_coins, dtype=np.float32), (len(train_x), 1, 1))
            val_corr = np.tile(np.eye(num_coins, dtype=np.float32), (len(val_x), 1, 1))
            test_corr = np.tile(np.eye(num_coins, dtype=np.float32), (len(test_x), 1, 1))

        model = RelationalMultiTaskModel(input_dim=input_dim, hidden_dim=hidden_dim, num_coins=num_coins).to(self.device)
        optimizer = torch.optim.Adam(model.parameters(), lr=lr)
        train_target, val_target, metric_key = self._target_values(split, target_key)
        target_mean, target_std = self._price_target_scaler(train_target)
        train_target_scaled = (train_target - target_mean) / target_std

        for _ in range(epochs):
            model.train()
            x = self._prepare_tensor(train_x)
            pred = model(x, self._prepare_tensor(train_corr))

            price_loss = torch.nn.MSELoss()(pred["price"], self._prepare_tensor(train_target_scaled))
            direction_loss = torch.nn.BCELoss()(pred["direction"], self._prepare_tensor(split["train"]["y_direction"]))
            volatility_loss = torch.nn.MSELoss()(pred["volatility"], self._prepare_tensor(split["train"]["y_volatility"]))
            loss = price_loss + direction_loss + volatility_loss

            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

        model.eval()
        with torch.no_grad():
            val_pred = model(self._prepare_tensor(val_x), self._prepare_tensor(val_corr))
            test_pred = model(self._prepare_tensor(test_x), self._prepare_tensor(test_corr))

        target_metrics = compute_regression_metrics(val_target, val_pred["price"].cpu().numpy() * target_std + target_mean)
        val_direction_metrics = compute_classification_metrics(split["val"]["y_direction"].astype(int), (val_pred["direction"].cpu().numpy() >= 0.5).astype(int))
        test_target_metrics = compute_regression_metrics(
            split["test"][target_key],
            test_pred["price"].cpu().numpy() * target_std + target_mean,
        )
        test_direction_metrics = compute_classification_metrics(
            split["test"]["y_direction"].astype(int),
            (test_pred["direction"].cpu().numpy() >= 0.5).astype(int),
        )
        checkpoint_path = self._save_checkpoint(model, "relational_multitask", input_dim, hidden_dim)

        return {
            "model": "relational_multitask" if metric_key == "price" else "relational_multitask_return",
            "metrics": {
                metric_key: target_metrics,
                "direction": val_direction_metrics,
            },
            "test_metrics": {
                metric_key: test_target_metrics,
                "direction": test_direction_metrics,
            },
            "loss": float(loss.item()),
            "checkpoint": checkpoint_path,
            "attention_shape": tuple(val_pred["attention"].shape),
        }
