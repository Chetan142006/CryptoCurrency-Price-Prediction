"""Experimental forecasts using the versioned single and pair LSTM artifacts."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import asyncio
import logging
import subprocess
import sys
import threading

import numpy as np
import pandas as pd
import torch
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.auth import current_user, database, require_same_origin
from backend.app.db.models import Asset, MarketCandle, ModelVersion, Prediction, User
from src.features.pairwise import pairwise_features
from src.features.technical_indicators import FeatureEngineer
from src.models.multitask import MultiTaskLSTM
from src.models.pairwise_multitask import PairwiseMultiTaskModel
from src.training.model_artifact import load_model_artifact

router = APIRouter(prefix="/api/predictions", tags=["predictions"])
PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_ROOT = PROJECT_ROOT / "results" / "pairwise"
logger = logging.getLogger(__name__)
training_lock = threading.Lock()


class ForecastRequest(BaseModel):
    target: str
    partner: str | None = None
    horizon: int = 1
    model: str = "single"


@router.post("/train-single-forecast", dependencies=[Depends(require_same_origin)])
def train_single_forecast(body: ForecastRequest, user: User = Depends(current_user), session: Session = Depends(database)):
    """Train the requested single model, then create a forecast from its saved artifact."""
    target = body.target.upper()
    partner = body.partner.upper() if body.partner else next((s for s in ("BTCUSDT", "ETHUSDT", "BNBUSDT") if s != target), "")
    supported = set(session.scalars(select(Asset.symbol).where(Asset.symbol.in_([target, partner]), Asset.is_supported.is_(True))).all())
    if target == partner or body.horizon not in (1, 4) or target not in supported or partner not in supported:
        raise HTTPException(422, "Select two different supported assets and a 1-hour or 4-hour horizon")
    if not training_lock.acquire(blocking=False):
        raise HTTPException(409, "Another model is training. Please wait for it to finish.")
    try:
        try:
            result = subprocess.run(
                [sys.executable, "-m", "scripts.train_pairwise_pilot", "--target", target,
                 "--partner", partner, "--horizon", str(body.horizon), "--single-only"],
                cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=600, check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise HTTPException(504, "Model training timed out after 10 minutes") from error
        if result.returncode:
            logger.error("Single-model training failed: %s", result.stderr[-4000:])
            raise HTTPException(422, "Training failed. Check that both assets have sufficient aligned closed hourly candles; see backend logs for details.")
        return forecast(ForecastRequest(target=target, partner=partner, horizon=body.horizon, model="single"), user, session)
    finally:
        training_lock.release()


def select_artifact(target, partner, horizon, variant):
    """Find only locally generated artifacts matching the requested combination."""
    if variant not in ("single", "pair_with_relationship") or horizon not in (1, 4) or target == partner:
        raise HTTPException(422, "Select different assets, horizon 1 or 4, and a supported model")
    for directory in sorted(MODEL_ROOT.iterdir(), reverse=True) if MODEL_ROOT.exists() else []:
        path = directory / f"{variant}.pt"
        if not path.is_file():
            continue
        artifact = load_model_artifact(path)
        meta = artifact["metadata"]
        if (meta["target_symbol"], meta["partner_symbol"], meta["horizon"], meta["model_type"]) == (target, partner, horizon, variant):
            return path, artifact
    raise HTTPException(404, "No matching experimental model artifact")


def forecast_from_candles(frame, artifact, now=None):
    """Recreate causal training features and use only complete, recent candles."""
    meta, params = artifact["metadata"], artifact["metadata"]["model_parameters"]
    frame = frame.copy()
    frame["open_time"] = pd.to_datetime(frame.open_time, utc=True)
    frame = FeatureEngineer().build_features(frame)
    groups = [frame[frame.symbol == symbol].set_index("open_time") for symbol in (meta["target_symbol"], meta["partner_symbol"])]
    if any(group.empty for group in groups) or not groups[0].index.equals(groups[1].index):
        raise ValueError("Coin candle timestamps are missing or not aligned")
    times = groups[0].index
    if (times.to_series().diff().dropna() != pd.Timedelta(hours=1)).any():
        raise ValueError("Hourly candles contain gaps")
    origin = times[-1] + pd.Timedelta(hours=1)
    now = pd.Timestamp(now or datetime.now(UTC))
    if origin > now or now - origin > pd.Timedelta(hours=2):
        raise ValueError("Latest closed candle is stale or incomplete; start live data recovery")
    length = meta["sequence_length"]
    if len(times) < max(length, meta["correlation_window"] + 1):
        raise ValueError("Not enough closed candles for model inputs")
    values = np.stack([group[meta["feature_names"]].tail(length).to_numpy(float) for group in groups])
    scaler = meta["scaler"]
    scaled = (values - np.asarray(scaler["mean"])[:, None, :]) / np.asarray(scaler["scale"])[:, None, :]
    relations = pairwise_features(groups[0]["returns"], groups[1]["returns"], meta["correlation_window"])
    relation = (relations[meta["relationship_names"]].iloc[-1].to_numpy(float) - np.asarray(scaler["relationship_mean"])) / np.asarray(scaler["relationship_scale"])
    if not np.isfinite(scaled).all() or not np.isfinite(relation).all():
        raise ValueError("Model features are incomplete or non-finite")
    paired = meta["model_type"] == "pair_with_relationship"
    model = PairwiseMultiTaskModel(params["input_dim"], params["relation_dim"], params["hidden_dim"]) if paired else MultiTaskLSTM(params["input_dim"], hidden_dim=params["hidden_dim"])
    model.load_state_dict(artifact["model_state_dict"])
    model.eval()
    with torch.no_grad():
        tensor = torch.tensor(scaled[None], dtype=torch.float32)
        output = model(tensor, torch.tensor(relation[None], dtype=torch.float32)) if paired else model(tensor[:, 0])
        predicted_return = float((output["return"] if paired else output["price"]).item() * params["return_std"] + params["return_mean"])
        probability = float((torch.sigmoid(output["direction"]) if paired else output["direction"]).item())
        volatility = float(torch.nn.functional.softplus(output["volatility"]).item() * params["volatility_scale"])
    current_price = float(groups[0].close.iloc[-1])
    return {"origin": origin.to_pydatetime(), "target_time": (origin + pd.Timedelta(hours=meta["horizon"])).to_pydatetime(),
            "current_price": current_price, "predicted_return": predicted_return,
            "predicted_price": current_price * (1 + predicted_return), "direction_probability": probability,
            "predicted_direction": "up" if probability >= .5 else "down", "predicted_volatility": volatility}


@router.post("/forecast", dependencies=[Depends(require_same_origin)])
def forecast(body: ForecastRequest, user: User = Depends(current_user), session: Session = Depends(database)):
    target = body.target.upper()
    if body.model != "single" and not body.partner:
        raise HTTPException(422, "Partner asset is required for pairwise forecasts")
    partner = body.partner.upper() if body.partner else next((symbol for symbol in ("BTCUSDT", "ETHUSDT", "BNBUSDT") if symbol != target), "")
    assets = {asset.symbol: asset for asset in session.scalars(select(Asset).where(Asset.symbol.in_([target, partner]), Asset.is_supported.is_(True))).all()}
    if target not in assets or partner not in assets:
        raise HTTPException(404, "Asset not supported")
    path, artifact = select_artifact(target, partner, body.horizon, body.model)
    rows = session.execute(select(Asset.symbol, MarketCandle.open_time, MarketCandle.open, MarketCandle.high,
        MarketCandle.low, MarketCandle.close, MarketCandle.volume).join(Asset, Asset.id == MarketCandle.asset_id)
        .where(Asset.symbol.in_([target, partner]), MarketCandle.interval == "1h", MarketCandle.is_closed.is_(True))
        .order_by(Asset.symbol, MarketCandle.open_time)).all()
    frame = pd.DataFrame(rows, columns=["symbol", "open_time", "open", "high", "low", "close", "volume"])
    try:
        result = forecast_from_candles(frame, artifact)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    meta = artifact["metadata"]
    version_name = f"{meta['model_version']}_{body.model}"
    version = session.scalar(select(ModelVersion).where(ModelVersion.name == version_name))
    if version is None:
        period = meta["training_period"]
        version = ModelVersion(name=version_name, model_type=body.model, target_asset_id=assets[target].id,
            partner_asset_id=assets[partner].id if body.model != "single" else None, horizon_hours=body.horizon,
            artifact_path=str(path), feature_schema={"features": meta["feature_names"], "scaler": meta["scaler"]},
            metrics=meta["metrics"], trained_from=pd.Timestamp(period["first_origin"]).to_pydatetime(),
            trained_to=pd.Timestamp(period["last_label"]).to_pydatetime())
        session.add(version)
        session.flush()
    prediction = Prediction(user_id=user.id, model_version_id=version.id, target_asset_id=assets[target].id,
        partner_asset_id=assets[partner].id if body.model != "single" else None, prediction_time=result["origin"],
        target_time=result["target_time"], horizon_hours=body.horizon, **{key: result[key] for key in (
            "current_price", "predicted_price", "predicted_return", "direction_probability", "predicted_direction", "predicted_volatility")})
    session.add(prediction)
    session.commit()
    return {"id": prediction.id, "model_version": version_name, "experimental": True, **result}


def settle_predictions(session: Session, user_id: int):
    """Populate actual results only after every future hourly candle has closed."""
    pending = session.scalars(select(Prediction).where(Prediction.user_id == user_id, Prediction.evaluation_status == "pending")).all()
    now = datetime.now(UTC)
    for prediction in pending:
        target_time = prediction.target_time.replace(tzinfo=UTC) if prediction.target_time.tzinfo is None else prediction.target_time
        origin = prediction.prediction_time.replace(tzinfo=UTC) if prediction.prediction_time.tzinfo is None else prediction.prediction_time
        if target_time > now:
            continue
        candles = session.scalars(select(MarketCandle).where(MarketCandle.asset_id == prediction.target_asset_id,
            MarketCandle.interval == "1h", MarketCandle.is_closed.is_(True), MarketCandle.open_time >= origin,
            MarketCandle.open_time < target_time).order_by(MarketCandle.open_time)).all()
        if len(candles) != prediction.horizon_hours:
            continue
        times = [pd.Timestamp(candle.open_time).tz_localize("UTC") if candle.open_time.tzinfo is None else pd.Timestamp(candle.open_time).tz_convert("UTC") for candle in candles]
        if times != list(pd.date_range(pd.Timestamp(origin), periods=prediction.horizon_hours, freq="h")):
            continue
        closes = np.array([prediction.current_price] + [candle.close for candle in candles], dtype=float)
        prediction.actual_price = float(closes[-1])
        prediction.actual_return = float(closes[-1] / closes[0] - 1)
        prediction.actual_direction = "up" if prediction.actual_return > 0 else "down"
        prediction.actual_volatility = float(np.sqrt(np.square(np.diff(np.log(closes))).sum()))
        prediction.evaluation_status = "completed"
    session.commit()


@router.post("/settle", dependencies=[Depends(require_same_origin)])
def settle(user: User = Depends(current_user), session: Session = Depends(database)):
    settle_predictions(session, user.id)
    return {"status": "checked"}


def settle_all_users(session_factory):
    """Resolve due forecasts without crossing user histories."""
    with session_factory() as session:
        user_ids = session.scalars(select(Prediction.user_id).where(Prediction.evaluation_status == "pending").distinct()).all()
        for user_id in user_ids:
            settle_predictions(session, user_id)


async def run_settlement_worker(session_factory):
    """Periodically check for outcomes; retry after temporary database errors."""
    while True:
        try:
            await asyncio.to_thread(settle_all_users, session_factory)
        except Exception:
            logger.exception("Prediction settlement failed; retrying")
        await asyncio.sleep(60)
