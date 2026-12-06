"""Database tables for the forecasting web application.

The classes are intentionally kept together during the foundation step so the
relationships are easy to review. Repository classes are added only when a
feature starts using a table.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class shared by every application table."""


class TimestampedRecord:
    """Common creation timestamp for records that need an audit trail."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )


class User(Base, TimestampedRecord):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class UserSession(Base, TimestampedRecord):
    __tablename__ = "user_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    refresh_token_hash: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Asset(Base, TimestampedRecord):
    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    base_asset: Mapped[str] = mapped_column(String(20), nullable=False)
    quote_asset: Mapped[str] = mapped_column(String(20), nullable=False, default="USDT")
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_supported: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class MarketCandle(Base, TimestampedRecord):
    __tablename__ = "market_candles"
    __table_args__ = (UniqueConstraint("asset_id", "interval", "open_time", name="uq_market_candle"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"), nullable=False, index=True)
    interval: Mapped[str] = mapped_column(String(10), nullable=False)
    open_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    close_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    open: Mapped[float] = mapped_column(Float, nullable=False)
    high: Mapped[float] = mapped_column(Float, nullable=False)
    low: Mapped[float] = mapped_column(Float, nullable=False)
    close: Mapped[float] = mapped_column(Float, nullable=False)
    volume: Mapped[float] = mapped_column(Float, nullable=False)
    is_closed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    source: Mapped[str] = mapped_column(String(40), default="binance", nullable=False)


class TechnicalFeature(Base, TimestampedRecord):
    __tablename__ = "technical_features"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candle_id: Mapped[int] = mapped_column(ForeignKey("market_candles.id", ondelete="CASCADE"), unique=True, nullable=False)
    returns: Mapped[float] = mapped_column(Float, nullable=False)
    sma_14: Mapped[float] = mapped_column(Float, nullable=False)
    ema_12: Mapped[float] = mapped_column(Float, nullable=False)
    rsi_14: Mapped[float] = mapped_column(Float, nullable=False)
    rolling_volatility: Mapped[float] = mapped_column(Float, nullable=False)


class AssetPair(Base, TimestampedRecord):
    __tablename__ = "asset_pairs"
    __table_args__ = (
        UniqueConstraint("first_asset_id", "second_asset_id", name="uq_asset_pair"),
        CheckConstraint("first_asset_id < second_asset_id", name="ck_asset_pair_canonical_order"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    first_asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"), nullable=False)
    second_asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class PairwiseMetric(Base, TimestampedRecord):
    __tablename__ = "pairwise_metrics"
    __table_args__ = (UniqueConstraint("pair_id", "interval", "window_size", "computed_at", name="uq_pair_metric"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pair_id: Mapped[int] = mapped_column(ForeignKey("asset_pairs.id", ondelete="CASCADE"), nullable=False, index=True)
    interval: Mapped[str] = mapped_column(String(10), nullable=False)
    window_size: Mapped[int] = mapped_column(Integer, nullable=False)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    return_correlation: Mapped[float] = mapped_column(Float, nullable=False)
    lag_correlation: Mapped[float | None] = mapped_column(Float)
    beta_first_to_second: Mapped[float | None] = mapped_column(Float)
    spread_return: Mapped[float | None] = mapped_column(Float)


class ModelVersion(Base, TimestampedRecord):
    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    model_type: Mapped[str] = mapped_column(String(60), nullable=False)
    target_asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"), nullable=False)
    partner_asset_id: Mapped[int | None] = mapped_column(ForeignKey("assets.id"))
    horizon_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    artifact_path: Mapped[str] = mapped_column(Text, nullable=False)
    feature_schema: Mapped[dict] = mapped_column(JSON, nullable=False)
    metrics: Mapped[dict] = mapped_column(JSON, nullable=False)
    trained_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    trained_to: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Prediction(Base, TimestampedRecord):
    __tablename__ = "predictions"
    __table_args__ = (CheckConstraint("target_time > prediction_time", name="ck_prediction_target_after_request"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    model_version_id: Mapped[int] = mapped_column(ForeignKey("model_versions.id"), nullable=False)
    target_asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"), nullable=False)
    partner_asset_id: Mapped[int | None] = mapped_column(ForeignKey("assets.id"))
    prediction_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    target_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    horizon_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    current_price: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_price: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_return: Mapped[float] = mapped_column(Float, nullable=False)
    direction_probability: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_direction: Mapped[str] = mapped_column(String(10), nullable=False)
    predicted_volatility: Mapped[float] = mapped_column(Float, nullable=False)
    actual_price: Mapped[float | None] = mapped_column(Float)
    actual_return: Mapped[float | None] = mapped_column(Float)
    actual_direction: Mapped[str | None] = mapped_column(String(10))
    actual_volatility: Mapped[float | None] = mapped_column(Float)
    evaluation_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)


class UserWatchlist(Base, TimestampedRecord):
    __tablename__ = "user_watchlists"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    asset_id: Mapped[int | None] = mapped_column(ForeignKey("assets.id"))
    pair_id: Mapped[int | None] = mapped_column(ForeignKey("asset_pairs.id"))


class UserPreference(Base, TimestampedRecord):
    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    default_asset_id: Mapped[int | None] = mapped_column(ForeignKey("assets.id"))
    default_pair_id: Mapped[int | None] = mapped_column(ForeignKey("asset_pairs.id"))
    theme: Mapped[str] = mapped_column(String(20), default="system", nullable=False)
    dashboard_layout: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
