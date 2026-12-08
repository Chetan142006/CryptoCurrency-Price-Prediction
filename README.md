# Coinfluence — Cryptocurrency Price Prediction

A local cryptocurrency research application that explores BTC, ETH and BNB market data and compares short-term forecasting models.

![Coinfluence project logo](docs/LOGO.jpg)

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Installation](#installation)
- [Usage](#usage)
- [Contributing](#contributing)
- [License](#license)

## Features

- Displays historical candlestick and volume charts and live market updates.
- Predicts price, return, direction and volatility for 1-hour and 4-hour horizons.
- Compares coin relationships and model results with baseline forecasts.
- Saves prediction history, watchlists and user preferences.

Predictions are experimental and are not financial advice.

## Tech Stack

- **Frontend:** React, Vite, Recharts and Lucide React.
- **Backend:** Python, FastAPI, Uvicorn and SQLAlchemy.
- **Database:** PostgreSQL.
- **Machine learning:** PyTorch, scikit-learn, pandas, NumPy and technical indicators.
- **Data source:** Binance public REST and WebSocket APIs; no API key is required.
- **Testing and CI:** pytest, frontend build and GitHub Actions.

### Architecture

```text
Binance market data -> FastAPI -> PostgreSQL -> Features and models
                           |                         |
                           +------ React app <-------+
```

The backend downloads historical hourly candles and receives live updates from Binance's public APIs; no Binance API key is needed. PostgreSQL stores candles, accounts and predictions. PyTorch models use closed candles to make forecasts, and the React app displays the results.

The research models include single-coin and two-coin LSTM-based multitask models, with persistence and gradient-boosting baselines. See [example evaluation results](docs/demo-results.md).

## Installation

These instructions use **Windows PowerShell**. Run commands from the project folder containing `requirements.txt`.

### 1. Clone the repository and install prerequisites

```powershell
git clone https://github.com/Chetan142006/CryptoCurrency-Price-Prediction.git
cd CryptoCurrency-Price-Prediction
```

Skip cloning if you already have the project folder.

Install Python 3.13, Node.js 22 with npm, and PostgreSQL. Start the PostgreSQL service and make sure you have internet access.

### 2. Create the database

In pgAdmin, connect as a PostgreSQL administrator and open the Query Tool. Run each statement separately, choosing your own password:

```sql
CREATE ROLE crypto_app LOGIN PASSWORD 'choose-your-own-password';
CREATE DATABASE crypto_forecasting OWNER crypto_app;
```

Skip this step if you already have a suitable database and user. `CREATE DATABASE` must run outside a transaction.

### 3. Create the configuration file

Create a file named `.env` in the project folder if it does not already exist. Replace the database username, password and database name with your own values:

```text
DATABASE_URL=postgresql+psycopg://crypto_app:YOUR_PASSWORD@localhost:5432/crypto_forecasting
FRONTEND_ORIGIN=http://localhost:3000
BINANCE_REST_URL=https://data-api.binance.vision
BINANCE_WEBSOCKET_URL=wss://data-stream.binance.vision
LIVE_MARKET_ENABLED=false
```

URL-encode special characters in the database username or password. Keep `.env` private and do not commit it to Git. Leave live updates disabled while preparing a consistent dataset; enable them after training.

### 4. Install dependencies and initialize the database

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm --prefix frontend install
.\.venv\Scripts\python.exe -m scripts.initialize_database
```

If the Python launcher cannot find Python 3.13, use the path to the installed Python executable in place of `py -3.13`. An incomplete existing `.venv` must be repaired or recreated before installing dependencies.

### 5. Download historical data

```powershell
.\.venv\Scripts\python.exe -m scripts.backfill_candles --days 365
```

This can take time. Keep the downloaded data unchanged while training and evaluating so the data boundaries and scalers remain consistent.

### 6. Prepare the models

Forecasts require trusted model artifacts in `results/pairwise/`. If you already have compatible artifacts, keep them there and skip training. A fresh Git clone does not include `results/`, so either transfer trusted artifacts or train them.

To train all supported target/partner combinations and both horizons, including baselines, run:

```powershell
$coins = @('BTCUSDT', 'ETHUSDT', 'BNBUSDT')
foreach ($target in $coins) {
    foreach ($partner in $coins) {
        if ($target -eq $partner) { continue }
        foreach ($horizon in @(1, 4)) {
            .\.venv\Scripts\python.exe -m scripts.train_pairwise_pilot --target $target --partner $partner --horizon $horizon
            if ($LASTEXITCODE -ne 0) { throw "Pair training failed: $target / $partner / $horizon" }
            .\.venv\Scripts\python.exe -m scripts.train_baseline_pilot --target $target --partner $partner --horizon $horizon
            if ($LASTEXITCODE -ne 0) { throw "Baseline training failed: $target / $partner / $horizon" }
        }
    }
}
```

Training all combinations can take substantial time. For only one combination, for example:

```powershell
.\.venv\Scripts\python.exe -m scripts.train_pairwise_pilot --target BTCUSDT --partner ETHUSDT --horizon 1
```

The Model Evaluation page also needs a compatible report in `results/evaluation/`. To generate reports after training, run the following in order and check that each command succeeds:

```powershell
.\.venv\Scripts\python.exe -m scripts.run_walk_forward
.\.venv\Scripts\python.exe -m scripts.complete_evaluation_report
.\.venv\Scripts\python.exe -m scripts.evaluate_pair_ablation
```

Reports require matching artifacts, scalers and data boundaries. Results from a new dataset can differ from earlier results.

### 7. Enable live updates

Change `LIVE_MARKET_ENABLED=false` to `LIVE_MARKET_ENABLED=true` in your `.env` file. Restart the backend after any later change to this setting.

## Usage

### Run the project every time

After first-time setup, you do **not** need to reinstall dependencies or retrain models each time.

1. Start the PostgreSQL service.
2. Open PowerShell in the project folder and run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\start_demo.ps1
   ```

3. Open **[http://localhost:3000](http://localhost:3000)** in your browser. The script starts the backend and frontend but does not open the browser automatically.
4. Register or log in, choose a coin, generate a forecast, compare a pair and view your prediction history.

The script prints the backend and frontend process IDs. To stop them, run `Stop-Process -Id <PID>` for each printed ID. Ports 3000 and 8000 must be available. Backend health: [http://localhost:8000/health](http://localhost:8000/health).

### Run manually instead

Use two PowerShell windows, both opened in the project folder:

```powershell
# Window 1: backend
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host localhost --port 8000
```

```powershell
# Window 2: frontend
npm --prefix frontend run dev
```

Open [http://localhost:3000](http://localhost:3000). Press `Ctrl+C` in each window to stop the services. Use `localhost` consistently for the app and API so login cookies work correctly.

### Run tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests
npm --prefix frontend run build
```

For a full local flow, register, log in, select a coin, generate a forecast, compare a pair, view history and log out. `python -m scripts.verify_web_flow` also tests the API flow but creates a labelled account and forecast in the configured database. `python -m scripts.verify_live_reconnect` tests the Binance connection and may backfill candles; use a database intended for testing.

### Troubleshooting

- **Database connection failed:** Check that PostgreSQL is running and the database details in `.env` are correct.
- **Python environment missing or broken:** Recreate `.venv` and install the dependencies from step 4.
- **Port already in use:** Stop the existing process using port 3000 or 8000 before starting the demo again.
- **No forecast or evaluation:** Check for matching model artifacts, an evaluation report and recent, continuous closed candles.
- **Live feed disconnected:** Check internet access and Binance endpoint settings. Displayed values may be stale until reconnection.

### Project structure

| Folder | Purpose |
| --- | --- |
| `backend/` | API and application services |
| `frontend/` | React browser application |
| `src/` | Data processing, features and models |
| `scripts/` | Setup, data, training and verification commands |
| `configs/`, `migrations/` | Configuration and database migrations |
| `tests/` | Automated backend tests |
| `results/` | Local model artifacts and evaluation reports |
| `docs/`, `project_handoff/` | Supporting reports and accuracy research |

This project is intended for local research and demonstration. Online deployment is not included in this guide.

## Contributing

1. Fork the repository.
2. Create a branch: `git checkout -b feature/your-feature`.
3. Make your changes and run the tests.
4. Commit and push your branch.
5. Open a pull request describing your changes.

## License

No license has been specified for this repository yet.
