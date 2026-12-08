from datetime import UTC, datetime, timedelta

import numpy as np
import torch
from sqlalchemy import select

from backend.app.db.models import Asset, MarketCandle, ModelVersion, Prediction, User
from backend.app.prediction_api import router as prediction_router, settle_predictions
from src.models.multitask import MultiTaskLSTM
from src.models.pairwise_multitask import PairwiseMultiTaskModel
from src.training.model_artifact import save_model_artifact
from src.training.paired_dataset import build_paired_dataset
from tests.test_auth_api import make_client
from tests.test_paired_dataset import market_frame


def test_train_single_forecast_runs_requested_horizon(tmp_path, monkeypatch):
    from types import SimpleNamespace
    client, factory = make_client(tmp_path)
    client.app.include_router(prediction_router)
    credentials = {"email": "training@example.com", "password": "a-long-test-password"}
    client.post("/api/auth/register", json={"name": "Training", **credentials})
    client.post("/api/auth/login", json=credentials)
    with factory() as session:
        session.add_all([Asset(symbol="BTCUSDT", base_asset="BTC", quote_asset="USDT", display_name="BTC"),
                         Asset(symbol="ETHUSDT", base_asset="ETH", quote_asset="USDT", display_name="ETH")])
        session.commit()
    calls = []
    def run(command, **kwargs):
        calls.append(command)
        return SimpleNamespace(returncode=0, stderr="")
    monkeypatch.setattr("backend.app.prediction_api.subprocess.run", run)
    monkeypatch.setattr("backend.app.prediction_api.forecast", lambda body, user, session: {"horizon": body.horizon})
    for horizon in (1, 4):
        response = client.post("/api/predictions/train-single-forecast", json={"target": "BTCUSDT", "partner": "ETHUSDT", "horizon": horizon})
        assert response.status_code == 200, response.text
        assert response.json()["horizon"] == horizon
        assert calls[-1][-3:] == ["--horizon", str(horizon), "--single-only"]
    invalid = client.post("/api/predictions/train-single-forecast", json={"target": "BTCUSDT", "partner": "BTCUSDT", "horizon": 1})
    assert invalid.status_code == 422
    assert len(calls) == 2


def test_forecast_saves_and_settles_with_closed_future_candle(tmp_path, monkeypatch):
    client, factory = make_client(tmp_path)
    client.app.include_router(prediction_router)
    credentials = {"email": "forecast@example.com", "password": "a-long-test-password"}
    assert client.post("/api/auth/register", json={"name": "Forecast", **credentials}).status_code == 201
    assert client.post("/api/auth/login", json=credentials).status_code == 200
    frame = market_frame()
    frame["symbol"] = frame.symbol.map({"BTC": "BTCUSDT", "ETH": "ETHUSDT"})
    end = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(hours=300)
    frame["open_time"] = frame.groupby("symbol").cumcount().map(lambda n: start + timedelta(hours=int(n)))
    dataset = build_paired_dataset(frame, "BTCUSDT", "ETHUSDT", 1, 12, 12)
    metadata = {key: dataset[key] for key in ("feature_names", "relationship_names", "scaler", "sequence_length", "correlation_window", "horizon", "target_symbol", "partner_symbol")}
    metadata.update(model_type="single", model_version="test", training_period={"first_origin": start.isoformat(), "last_label": (start + timedelta(hours=200)).isoformat()},
        data_source="test", metrics={}, model_parameters={"input_dim": 8, "hidden_dim": 16, "relation_dim": 4, "return_mean": 0., "return_std": .01, "volatility_scale": .01, "include_relationship": False})
    artifact_path = tmp_path / "models" / "run" / "single.pt"
    save_model_artifact(artifact_path, MultiTaskLSTM(8, hidden_dim=16), metadata)
    pair_metadata = dict(metadata, model_type="pair_with_relationship")
    save_model_artifact(artifact_path.parent / "pair_with_relationship.pt", PairwiseMultiTaskModel(8, 4, 16), pair_metadata)
    monkeypatch.setattr("backend.app.prediction_api.MODEL_ROOT", tmp_path / "models")
    with factory() as session:
        for symbol in ("BTCUSDT", "ETHUSDT"):
            asset = Asset(symbol=symbol, base_asset=symbol[:-4], quote_asset="USDT", display_name=symbol)
            session.add(asset)
            session.flush()
            for row in frame[frame.symbol == symbol].itertuples():
                session.add(MarketCandle(asset_id=asset.id, interval="1h", open_time=row.open_time,
                    close_time=row.open_time + timedelta(hours=1, milliseconds=-1), open=row.open, high=row.high,
                    low=row.low, close=row.close, volume=row.volume, is_closed=True))
        session.commit()
    response = client.post("/api/predictions/forecast", json={"target": "BTCUSDT", "horizon": 1})
    assert response.status_code == 200, response.text
    assert response.json()["experimental"] is True
    assert len(client.get("/api/predictions/history").json()) == 1
    pair = client.post("/api/predictions/forecast", json={"target": "BTCUSDT", "partner": "ETHUSDT", "horizon": 1, "model": "pair_with_relationship"})
    assert pair.status_code == 200, pair.text
    assert client.post("/api/predictions/forecast", json={"target": "BTCUSDT", "model": "pair_with_relationship"}).status_code == 422
    with factory() as session:
        prediction = session.scalar(select(Prediction).where(Prediction.id == response.json()["id"]))
        # Create a completed past horizon without modifying the original market records.
        prediction.prediction_time = start + timedelta(hours=200)
        prediction.target_time = start + timedelta(hours=201)
        origin_candle = session.scalar(select(MarketCandle).where(MarketCandle.asset_id == prediction.target_asset_id,
            MarketCandle.open_time == start + timedelta(hours=199)))
        prediction.current_price = origin_candle.close
        session.commit()
        settle_predictions(session, prediction.user_id)
        assert prediction.evaluation_status == "completed"
        assert np.isfinite(prediction.actual_volatility)
        assert prediction.actual_price is not None


def test_watchlist_is_user_scoped_and_duplicate_safe(tmp_path):
    client, factory = make_client(tmp_path)
    with factory() as session:
        session.add_all([Asset(symbol="BTCUSDT", base_asset="BTC", quote_asset="USDT", display_name="BTC"),
                         Asset(symbol="ETHUSDT", base_asset="ETH", quote_asset="USDT", display_name="ETH")])
        session.commit()
    credentials = {"email": "watch@example.com", "password": "a-long-test-password"}
    client.post("/api/auth/register", json={"name": "Watch", **credentials})
    client.post("/api/auth/login", json=credentials)
    first = client.post("/api/watchlist", json={"symbol": "BTCUSDT", "partner": "ETHUSDT"})
    second = client.post("/api/watchlist", json={"symbol": "ETHUSDT", "partner": "BTCUSDT"})
    assert first.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    assert len(client.get("/api/watchlist").json()) == 1
    client.post("/api/auth/logout")
    other = {"email": "other@example.com", "password": "another-long-password"}
    client.post("/api/auth/register", json={"name": "Other", **other})
    client.post("/api/auth/login", json=other)
    assert client.get("/api/watchlist").json() == []
    assert client.delete(f"/api/watchlist/{first.json()['id']}").status_code == 404
    client.post("/api/auth/logout")
    client.post("/api/auth/login", json=credentials)
    assert client.delete(f"/api/watchlist/{first.json()['id']}").status_code == 200
    assert client.post("/api/preferences", json={"theme": "dark", "default_symbol": "BTCUSDT"}).status_code == 200
    assert client.get("/api/preferences").json() == {"theme": "dark", "default_symbol": "BTCUSDT"}
