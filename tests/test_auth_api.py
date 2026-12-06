from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from datetime import UTC, datetime, timedelta

from backend.app.auth import router as auth_router
from backend.app.db.models import Asset, Base, MarketCandle, User
from backend.app.market_api import router as market_router


def make_client(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'auth.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    app = FastAPI()
    app.state.session_factory = sessionmaker(bind=engine)
    app.state.frontend_origin = "http://localhost:3000"
    app.state.secure_cookies = False
    app.include_router(auth_router)
    app.include_router(market_router)
    return TestClient(app), app.state.session_factory


def test_register_login_session_logout_and_protection(tmp_path):
    client, factory = make_client(tmp_path)
    credentials = {"email": "TEST@example.com", "password": "a-long-test-password"}
    assert client.get("/api/market/assets").status_code == 401
    assert client.post("/api/auth/register", json={"name": "Test", **credentials}).status_code == 201
    assert client.post("/api/auth/register", json={"name": "Test", **credentials}).status_code == 409
    with factory() as session:
        user = session.scalar(select(User))
        assert user.email == "test@example.com"
        assert credentials["password"] not in user.password_hash
    assert client.post("/api/auth/login", json={"email": credentials["email"], "password": "wrong"}).status_code == 401
    response = client.post("/api/auth/login", json=credentials)
    assert response.status_code == 200
    assert "httponly" in response.headers["set-cookie"].lower()
    assert client.get("/api/auth/me").status_code == 200
    assert client.get("/api/market/assets").status_code == 200
    assert client.post("/api/auth/logout", headers={"origin": "https://evil.example"}).status_code == 403
    assert client.post("/api/auth/logout", headers={"origin": "http://localhost:3000"}).status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_correlation_requires_login_and_uses_aligned_closed_candles(tmp_path):
    client, factory = make_client(tmp_path)
    credentials = {"email": "market@example.com", "password": "a-long-test-password"}
    with factory() as session:
        for symbol, multiplier in (("BTCUSDT", 1), ("ETHUSDT", 2)):
            asset = Asset(symbol=symbol, base_asset=symbol[:-4], quote_asset="USDT", display_name=symbol)
            session.add(asset)
            session.flush()
            for hour, close in enumerate((100, 110, 132, 171.6)):
                start = datetime(2024, 1, 1, tzinfo=UTC) + timedelta(hours=hour)
                session.add(MarketCandle(asset_id=asset.id, interval="1h", open_time=start,
                                         close_time=start + timedelta(hours=1), open=close * multiplier,
                                         high=close * multiplier, low=close * multiplier,
                                         close=close * multiplier, volume=1, is_closed=True))
        session.commit()
    assert client.get("/api/market/relationships?target=BTCUSDT&partner=ETHUSDT&window=3").status_code == 401
    client.post("/api/auth/register", json={"name": "Market", **credentials})
    client.post("/api/auth/login", json=credentials)
    response = client.get("/api/market/relationships?target=BTCUSDT&partner=ETHUSDT&window=3")
    assert response.status_code == 200
    assert abs(response.json()["return_correlation"] - 1.0) < 1e-8
    assert client.get("/api/market/relationships?target=BTCUSDT&partner=BTCUSDT").status_code == 422


def test_model_evaluation_requires_login_and_hides_local_artifact_paths(tmp_path, monkeypatch):
    import json
    from pathlib import Path

    client, _ = make_client(tmp_path)
    assert client.get("/api/models/evaluation").status_code == 401
    directory = tmp_path / "results" / "evaluation" / "run"
    directory.mkdir(parents=True)
    payload = {"method": "test", "warning": "experimental", "results": [{"target": "BTCUSDT", "partner": "ETHUSDT", "horizon": 1,
        "holdout": {"single": {}, "pair": {}, "pair_without_relationship": {"return": {"mae": 0.2}}, "gradient_boosting": {}, "persistence_down_mean_volatility": {"return": {"mae": 0.25}}, "artifact_directory": "private/path"}}]}
    (directory / "complete_evaluation.json").write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    credentials = {"email": "evaluation@example.com", "password": "a-long-test-password"}
    client.post("/api/auth/register", json={"name": "Evaluation", **credentials})
    client.post("/api/auth/login", json=credentials)
    response = client.get("/api/models/evaluation")
    assert response.status_code == 200
    assert "artifact_directory" not in response.text
    assert response.json()["results"][0]["target"] == "BTCUSDT"
    assert response.json()["results"][0]["holdout"]["persistence_down_mean_volatility"]["return"]["mae"] == 0.25
    assert response.json()["results"][0]["holdout"]["pair_without_relationship"]["return"]["mae"] == 0.2
