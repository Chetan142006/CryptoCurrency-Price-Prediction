# Architecture and Data Design

## Local-first architecture

```text
Binance REST history + Binance WebSocket live updates
                         |
                         v
      ingestion, validation, closed-candle persistence
                         |
                         v
 PostgreSQL: users, candles, features, pairs, models, predictions
                         |
                         v
 feature engineering -> training -> versioned model artifacts
                         |
                         v
       FastAPI REST API and browser WebSocket endpoint
                         |
                         v
                React / Next.js web application
```

The local version runs the frontend, FastAPI backend, and PostgreSQL on the
student's machine. Cloud deployment is intentionally deferred until this flow is
stable.

## Data-flow rules

1. Backfill historical 1-hour candles before model training.
2. Receive live updates for display, but only store a final candle as a closed
   candle.
3. Build all features using data at or before a candle's close time.
4. Build targets only from data after that close time.
5. Fit scalers on training data only.
6. Store the model, scaler, feature order, horizon, target asset, and evaluation
   metrics together as one versioned artifact.

## Core entities

| Entity | Responsibility |
| --- | --- |
| User | Account identity and preferences. |
| UserSession | Secure persistent login state. |
| Asset | A configurable supported cryptocurrency symbol. |
| MarketCandle | One OHLCV candle for an asset and interval. |
| TechnicalFeature | Derived features for one closed candle. |
| AssetPair | A canonical pair of two different assets. |
| PairwiseMetric | A calculated correlation, spread, beta, or lag metric. |
| ModelVersion | Immutable metadata and location of a trained model artifact. |
| Prediction | One request/result plus later actual outcome. |
| UserWatchlist | A user's saved asset or asset pair. |
| UserPreference | Display and default-selection preferences. |

## Required database constraints

- `users.email` is unique.
- `assets.symbol` is unique.
- `market_candles` is unique on `(asset_id, interval, open_time)`.
- `asset_pairs` stores assets in canonical order, preventing `BTC-ETH` and
  `ETH-BTC` duplicate pair records.
- `predictions.target_time` is later than `predictions.prediction_time`.
- A prediction references exactly one model version.

## Required model artifact metadata

Every model artifact contains:

- model architecture and weights;
- feature names in exact input order;
- feature scaler parameters;
- sequence length and horizon;
- target and optional partner symbol;
- training date range and data source;
- validation/test metrics; and
- model version identifier.

## API boundary

The frontend never calls Binance directly. It calls FastAPI, which validates,
caches, persists, and normalises data. This keeps provider details and data
consistency inside one backend boundary.
