# Local demo setup

This guide is for Windows PowerShell, PostgreSQL, Python and Node.js. Keep the
database private and use this configuration only for a local demonstration.

## First-time setup

1. Install Python, Node.js and PostgreSQL. Start the PostgreSQL service.
2. Create a PostgreSQL database and login with access to it using your preferred
   PostgreSQL administration tool. Copy `.env.example` to `.env` and set
   `DATABASE_URL` to that login and database; never commit this file. Use
   `FRONTEND_ORIGIN=http://localhost:3000`, `BINANCE_REST_URL=https://data-api.binance.vision`,
   `BINANCE_WEBSOCKET_URL=wss://data-stream.binance.vision` and
   `LIVE_MARKET_ENABLED=true` for live data.
3. From the project root:

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m scripts.initialize_database
   .\.venv\Scripts\python.exe -m scripts.backfill_candles --days 365
   npm --prefix frontend install
   ```

   Backfill uses Binance public market data and may take time. It inserts
   missing closed candles without overwriting existing records.

   Database initialization creates tables for users, sessions, assets, market
   candles, features, pairs, model versions, predictions, watchlists and
   preferences. It also seeds supported assets. Unique constraints protect
   candle and asset identities.
4. Forecasts require compatible model artifacts under `results/pairwise/`.
   These are local research outputs and must be transferred securely if absent.
   Alternatively train each desired directed target/partner and horizon, e.g.:

   ```powershell
   .\.venv\Scripts\python.exe -m scripts.train_pairwise_pilot --target BTCUSDT --partner ETHUSDT --horizon 1
   ```

   Repeat for the other desired combinations and horizons 1 and 4. Training
   can take substantial time. The evaluation page also requires a compatible
   `results/evaluation/*/complete_evaluation.json` report. Existing report
   results reflect their original dataset; do not claim regenerated results
   match without checking their data boundaries.

   To regenerate the research report, train the corresponding single-coin
   gradient-boosting pilot artifacts for each target and horizon using
   `scripts.train_baseline_pilot --help`, then run
   `scripts.run_walk_forward`, `scripts.complete_evaluation_report`, and
   `scripts.evaluate_pair_ablation` in that order. Each script writes local
   outputs; the fixed artifacts and data/scaler boundaries must match.

## Start the demo

With PostgreSQL running and prerequisites installed, from the project root:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_demo.ps1
```

Open http://localhost:3000. The script reports the process IDs; use
`Stop-Process -Id <PID>` for each printed ID when finished. It refuses to
start when ports 3000 or 8000 are already in use.

To start manually, use separate PowerShell terminals:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host localhost --port 8000
cd frontend
npm run dev
```

Both browser and backend should use localhost so session cookies work.
The API health endpoint is http://localhost:8000/health. If the live feed is
disconnected, check internet connectivity and the status in the Live Market
page. Forecasts reject stale or incomplete closed candles; allow backfill and
live recovery to finish.

## Verify

```powershell
.\.venv\Scripts\python.exe -m pytest -q
npm --prefix frontend run build
.\.venv\Scripts\python.exe -m scripts.verify_web_flow
.\.venv\Scripts\python.exe -m scripts.verify_live_reconnect
```

The web-flow script creates a labelled test account and forecast in the
configured database. The reconnect script opens a real Binance connection and
can insert missing closed candles. Never run either against an unintended
database. For the presentation flow and result context see
[demo script](demo-script.md) and [results](demo-results.md).
