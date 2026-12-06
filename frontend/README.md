# Coinfluence frontend

A React website for the local crypto research project. The browser talks only
to the FastAPI backend; historical and streaming data come through that backend.

## Run locally

1. Start PostgreSQL and configure the project `.env` as described in
   `../docs/live-market.md`. Set `FRONTEND_ORIGIN=http://localhost:3000`.
2. From the project root, start the backend:

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host localhost --port 8000
   ```

3. In another terminal, from this `frontend` directory:

   ```powershell
   npm install
   npm run dev
   ```

4. Visit `http://localhost:3000`, register or sign in, and explore the dashboard.
   Use `localhost` for both services so browser session cookies work correctly.

`LIVE_MARKET_ENABLED=true` enables Binance streaming and backfill recovery. If it
is off or disconnected, the dashboard shows that status and uses the last closed
candles where available. Forecasts reject stale closed candles. Models are
experimental and historical accuracy is shown on the model evaluation page.

For local deployment behind a different API address, set `VITE_API_URL` in the
frontend environment before starting Vite. This is a local demo, not a
production security configuration.

## Research views

The market explorer displays closed hourly OHLC candles and volume. The live
view displays the current stream snapshot, including its connection status and
last event time; retained values can be stale while disconnected. Forecasts use
closed candles only. Relationship charts calculate aligned hourly returns and a
48-consecutive-hour rolling correlation from the loaded history. Evaluation
compares the models in the local evaluation report; it does not imply that
results will generalise to future markets.

Prediction history shows predicted and actual values after settlement. Watchlist
items open the corresponding market or relationship view. Preferences are saved
to the authenticated user's account.

## Step 12 verification status

The frontend production build and backend suite (52 tests) passed locally.
On 2026-12-06, the PostgreSQL-backed API flow passed registration, login,
market-data retrieval, forecast creation, prediction history and logout using
`python -m scripts.verify_web_flow`. This creates a labelled test account and
forecast in the configured database. A controlled Binance disconnect and
reconnect passed using `python -m scripts.verify_live_reconnect`. Browser checks
covered registration, login, market selection, a 4-hour forecast, history,
watchlist add/open/remove, default-asset preference, logout and session revocation.
A 390×844 viewport was used to inspect mobile navigation and the forecast flow;
320×640 and 768×1024 layouts and overview control labels were also checked.
This is not exhaustive device or accessibility coverage. The persistence
baseline assumes no return, a down direction and training-set mean volatility.
The holdout comparison includes the fixed two-coin model without relationship
features. Reproduce its scores with `python -m scripts.evaluate_pair_ablation`;
the script verifies the original scaler, sample count and time boundaries before
writing a new report, without overwriting the original report.
Forecasts require matching trained artifacts and recent, contiguous closed
candles. Missing evaluation reports or data will leave the relevant view empty.
