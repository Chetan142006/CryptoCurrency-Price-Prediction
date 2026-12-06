# Product Requirements Document

## Project title

**Cross-Coin Cryptocurrency Forecasting and Relationship Analysis**

## 1. Purpose

Build a local-first web application for BTC, ETH, and BNB that combines live
market monitoring, individual cryptocurrency forecasting, and selected-pair
relationship analysis.

The project answers one research question:

> Does adding information from a selected partner coin improve a target coin's
> future price, return, direction, and volatility forecast compared with using
> the target coin alone?

This is an academic analytics and forecasting project. It does not place trades,
give investment advice, or claim guaranteed returns.

## 2. Supported assets and pairs

Version 1 supports these Binance spot symbols:

| Asset | Symbol |
| --- | --- |
| Bitcoin | `BTCUSDT` |
| Ethereum | `ETHUSDT` |
| Binance Coin | `BNBUSDT` |

Users may select any two different supported assets. The application must not
hard-code pair names, so more assets can be added later.

## 3. Forecasting requirements

For a selected target asset, the system returns:

- current price;
- predicted future price;
- predicted return;
- predicted direction and upward-direction probability; and
- predicted future realised volatility.

The required horizons are **1 hour** and **4 hours**. A 24-hour horizon is an
optional future addition and is enabled only after its evaluation is reliable.

The model receives only closed candles. The user interface can display a live
forming candle, but a forming candle must never be used as final model input or
as an evaluation target.

## 4. Pairwise relationship analysis

For a user-selected pair, the application calculates and visualises:

- return correlation over configurable historical windows;
- relative return / spread;
- rolling volatility for both assets;
- lagged correlation and exploratory lead-lag measures; and
- model comparison between target-only and target-plus-partner models.

Price-level correlation may be displayed for context, but return correlation is
the primary research measure.

## 5. Data requirements

- Primary provider: Binance public market data.
- Training interval: 1-hour OHLCV candles.
- Initial historical backfill: at least 1 year; preferred target: 3 years.
- Live dashboard: latest price and forming-candle updates approximately once per
  minute.
- Storage: persist closed candles, not an unbounded stream of individual ticks.
- Time standard: UTC for all ingestion, storage, calculation, and APIs.

## 6. Users and authentication

Users can register, log in with email and password, remain logged in securely,
and log out. Version 1 includes prediction history, a watchlist, and dashboard
preferences. Google sign-in is out of scope for Version 1.

## 7. Product pages

- Register and login
- Dashboard overview
- Single-coin forecasting
- Pairwise relationship analysis
- Live market view
- Prediction history
- Model evaluation

## 8. Model comparison

For each target asset, partner asset, and horizon, evaluate:

1. Persistence and zero-return baselines.
2. A target-only model.
3. A target-plus-partner model.
4. A target-plus-partner relational model using rolling relationship features.

The relational model is valuable only if its out-of-sample results are at least
as good as simpler baselines and its improvement is repeatable across
walk-forward evaluation windows.

## 9. Success criteria

- The local application supports the full user flow: register, log in, select a
  coin, view a prediction, select a pair, view relationship analysis, and view
  stored prediction history.
- Every forecast exposes its model version, horizon, timestamp, and inputs used.
- Actual outcomes are saved after the forecast horizon ends.
- Evaluation is chronological and leakage-safe.
- Results compare single-coin and pairwise models fairly.
- All automated tests pass before a demo.

## 10. Out of scope

- Automated trade execution
- Investment advice or promised accuracy
- Sub-minute prediction models
- Google login in Version 1
- Cloud deployment before the local college demo works

## 11. Delivery priority

1. Working local application and reproducible research results.
2. Clear final-year demonstration and documentation.
3. Optional low-cost cloud deployment after local acceptance.
