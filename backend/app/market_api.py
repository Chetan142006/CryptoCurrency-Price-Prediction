"""Authenticated market history, correlation, and user prediction history."""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
import pandas as pd
import json
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.auth import current_user, database, require_same_origin
from backend.app.db.models import Asset, AssetPair, MarketCandle, ModelVersion, Prediction, User, UserPreference, UserWatchlist

router = APIRouter(prefix="/api", tags=["market"])


@router.get("/models/evaluation")
def model_evaluation(user: User = Depends(current_user)):
    reports = sorted(Path("results/evaluation").glob("*/complete_evaluation.json"))
    if not reports:
        raise HTTPException(404, "No model evaluation report is available")
    report = json.loads(reports[-1].read_text(encoding="utf-8"))
    return {"method": report["method"], "warning": report["warning"],
            "results": [{"target": row["target"], "partner": row["partner"], "horizon": row["horizon"],
                         "holdout": {name: row["holdout"][name] for name in ("single", "pair", "pair_without_relationship", "gradient_boosting", "persistence_down_mean_volatility") if name in row["holdout"]}}
                        for row in report["results"]]}


class WatchlistRequest(BaseModel):
    symbol: str
    partner: str | None = None


class PreferenceRequest(BaseModel):
    theme: str = "system"
    default_symbol: str | None = None


@router.get("/market/assets")
def assets(user: User = Depends(current_user), session: Session = Depends(database)):
    records = session.scalars(select(Asset).where(Asset.is_supported.is_(True)).order_by(Asset.symbol)).all()
    return [{"symbol": item.symbol, "name": item.display_name, "quote": item.quote_asset} for item in records]


@router.get("/market/candles/{symbol}")
def candles(symbol: str, limit: int = Query(default=168, ge=1, le=1000),
            user: User = Depends(current_user), session: Session = Depends(database)):
    asset = session.scalar(select(Asset).where(Asset.symbol == symbol.upper(), Asset.is_supported.is_(True)))
    if asset is None:
        raise HTTPException(404, "Asset not supported")
    rows = session.scalars(select(MarketCandle).where(MarketCandle.asset_id == asset.id,
        MarketCandle.interval == "1h", MarketCandle.is_closed.is_(True)).order_by(MarketCandle.open_time.desc()).limit(limit)).all()
    return [{"open_time": row.open_time.isoformat(), "open": row.open, "high": row.high,
             "low": row.low, "close": row.close, "volume": row.volume} for row in reversed(rows)]


@router.get("/predictions/history")
def prediction_history(user: User = Depends(current_user), session: Session = Depends(database)):
    rows = session.scalars(select(Prediction).where(Prediction.user_id == user.id)
                           .order_by(Prediction.prediction_time.desc()).limit(100)).all()
    return [{"id": row.id, "target": session.get(Asset, row.target_asset_id).symbol,
             "partner": session.get(Asset, row.partner_asset_id).symbol if row.partner_asset_id else None,
             "model_version": session.get(ModelVersion, row.model_version_id).name,
             "horizon_hours": row.horizon_hours, "prediction_time": row.prediction_time.isoformat(), "target_time": row.target_time.isoformat(),
             "predicted_price": row.predicted_price, "predicted_return": row.predicted_return,
             "predicted_direction": row.predicted_direction, "predicted_volatility": row.predicted_volatility,
             "actual_price": row.actual_price, "actual_return": row.actual_return,
             "actual_direction": row.actual_direction, "actual_volatility": row.actual_volatility,
             "evaluation_status": row.evaluation_status} for row in rows]


@router.get("/market/relationships")
def relationships(target: str, partner: str, window: int = Query(default=48, ge=2, le=720),
                  user: User = Depends(current_user), session: Session = Depends(database)):
    target, partner = target.upper(), partner.upper()
    if target == partner:
        raise HTTPException(422, "Select two different assets")
    frames = []
    for symbol in (target, partner):
        asset = session.scalar(select(Asset).where(Asset.symbol == symbol, Asset.is_supported.is_(True)))
        if asset is None:
            raise HTTPException(404, f"Asset not supported: {symbol}")
        rows = session.execute(select(MarketCandle.open_time, MarketCandle.close).where(
            MarketCandle.asset_id == asset.id, MarketCandle.interval == "1h", MarketCandle.is_closed.is_(True))
            .order_by(MarketCandle.open_time.desc()).limit(window + 1)).all()
        if len(rows) < window + 1:
            raise HTTPException(422, "Not enough closed candles for this window")
        frame = pd.DataFrame(rows, columns=["time", symbol]).set_index("time").sort_index()
        frames.append(frame)
    aligned = pd.concat(frames, axis=1, join="inner").sort_index()
    if len(aligned) != window + 1 or (aligned.index.to_series().diff().dropna() != pd.Timedelta(hours=1)).any():
        raise HTTPException(422, "Coin candles are missing or not aligned")
    returns = aligned.pct_change().dropna()
    correlation = returns[target].corr(returns[partner])
    return {"target": target, "partner": partner, "window_hours": window,
            "as_of": aligned.index[-1].isoformat(),
            "return_correlation": None if pd.isna(correlation) else float(correlation)}


@router.get("/watchlist")
def get_watchlist(user: User = Depends(current_user), session: Session = Depends(database)):
    rows = session.scalars(select(UserWatchlist).where(UserWatchlist.user_id == user.id).order_by(UserWatchlist.id)).all()
    result = []
    for row in rows:
        pair = session.get(AssetPair, row.pair_id) if row.pair_id else None
        result.append({"id": row.id, "symbol": session.get(Asset, row.asset_id).symbol if row.asset_id else None,
                       "pair": [session.get(Asset, pair.first_asset_id).symbol, session.get(Asset, pair.second_asset_id).symbol] if pair else None})
    return result


@router.post("/watchlist", dependencies=[Depends(require_same_origin)])
def add_watchlist(body: WatchlistRequest, user: User = Depends(current_user), session: Session = Depends(database)):
    first = session.scalar(select(Asset).where(Asset.symbol == body.symbol.upper(), Asset.is_supported.is_(True)))
    if first is None:
        raise HTTPException(404, "Asset not supported")
    pair_id = None
    asset_id = first.id
    if body.partner:
        second = session.scalar(select(Asset).where(Asset.symbol == body.partner.upper(), Asset.is_supported.is_(True)))
        if second is None:
            raise HTTPException(404, "Partner asset not supported")
        if first.id == second.id:
            raise HTTPException(422, "Select different assets")
        first_id, second_id = sorted((first.id, second.id))
        pair = session.scalar(select(AssetPair).where(AssetPair.first_asset_id == first_id, AssetPair.second_asset_id == second_id))
        if pair is None:
            pair = AssetPair(first_asset_id=first_id, second_asset_id=second_id)
            session.add(pair)
            session.flush()
        pair_id, asset_id = pair.id, None
    existing = session.scalar(select(UserWatchlist).where(UserWatchlist.user_id == user.id,
        UserWatchlist.asset_id == asset_id, UserWatchlist.pair_id == pair_id))
    if existing is None:
        existing = UserWatchlist(user_id=user.id, asset_id=asset_id, pair_id=pair_id)
        session.add(existing)
        session.commit()
    return {"id": existing.id, "asset_id": asset_id, "pair_id": pair_id}


@router.delete("/watchlist/{item_id}", dependencies=[Depends(require_same_origin)])
def delete_watchlist(item_id: int, user: User = Depends(current_user), session: Session = Depends(database)):
    item = session.scalar(select(UserWatchlist).where(UserWatchlist.id == item_id, UserWatchlist.user_id == user.id))
    if item is None:
        raise HTTPException(404, "Watchlist item not found")
    session.delete(item)
    session.commit()
    return {"status": "removed"}


@router.get("/preferences")
def get_preferences(user: User = Depends(current_user), session: Session = Depends(database)):
    preference = session.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    asset = session.get(Asset, preference.default_asset_id) if preference and preference.default_asset_id else None
    return {"theme": preference.theme if preference else "system", "default_symbol": asset.symbol if asset else None}


@router.post("/preferences", dependencies=[Depends(require_same_origin)])
def set_preferences(body: PreferenceRequest, user: User = Depends(current_user), session: Session = Depends(database)):
    if body.theme not in ("system", "light", "dark"):
        raise HTTPException(422, "Theme must be system, light, or dark")
    asset = session.scalar(select(Asset).where(Asset.symbol == body.default_symbol.upper(), Asset.is_supported.is_(True))) if body.default_symbol else None
    if body.default_symbol and asset is None:
        raise HTTPException(404, "Asset not supported")
    preference = session.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    if preference is None:
        preference = UserPreference(user_id=user.id)
        session.add(preference)
    preference.theme = body.theme
    preference.default_asset_id = asset.id if asset else None
    session.commit()
    return {"theme": preference.theme, "default_symbol": asset.symbol if asset else None}
