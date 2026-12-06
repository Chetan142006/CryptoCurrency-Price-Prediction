from __future__ import annotations

import os
from typing import List

import numpy as np

try:
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel
except ImportError as exc:  # pragma: no cover
    raise RuntimeError("Install fastapi and uvicorn to run the prediction API.") from exc

from src.deployment.inference import MultiTaskPredictor

app = FastAPI(title="Cryptocurrency Forecast API", version="1.0.0")
_predictor = None


class PredictionRequest(BaseModel):
    sequence: List[List[float]]


def _get_predictor() -> MultiTaskPredictor:
    global _predictor
    if _predictor is None:
        checkpoint = os.getenv("MODEL_CHECKPOINT", "results/checkpoints/multitask.pt")
        input_dim = int(os.getenv("MODEL_INPUT_DIM", "3"))
        hidden_dim = int(os.getenv("MODEL_HIDDEN_DIM", "16"))
        _predictor = MultiTaskPredictor(checkpoint, input_dim=input_dim, hidden_dim=hidden_dim)
    return _predictor


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/predict")
def predict(request: PredictionRequest) -> dict[str, float]:
    try:
        return _get_predictor().predict(np.asarray(request.sequence, dtype=np.float32))
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
