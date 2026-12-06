# Coinfluence: setup and handover

This folder is a guide and experiment workspace. **It is not a standalone copy
of the app.** Keep it with the rest of the project source: `backend/`,
`frontend/`, `src/`, `scripts/`, `migrations/`, `tests/`, `configs/`,
`requirements.txt`, `.env.example` and `.gitignore`.

The application is a local research demo for BTC, ETH and BNB using hourly
Binance public market data. Forecasts are experimental, not financial advice.
Online deployment is intentionally deferred.

## 1. Prerequisites

- Windows with PowerShell, Python 3.13, Node.js with npm, and PostgreSQL.
- Internet access for dependencies and Binance market data.
- Enough disk space and compute for PyTorch, a year's candles and training.

Open PowerShell **at the project root**, i.e. the folder containing
`requirements.txt` and this `project_handoff` folder. All commands below
assume that location unless noted.

## 2. Prepare PostgreSQL

Start PostgreSQL and create a dedicated database and a login allowed to create
tables in it. A database administrator can do this in pgAdmin or psql. Choose
your own username, database and strong password; never paste a real password
into a repository, shared document, screenshot or chat.

For example, in pgAdmin connect as your PostgreSQL administrator, open the
Query Tool for the maintenance database and run the following **separately**,
substituting your own password locally:

```sql
CREATE ROLE crypto_app LOGIN PASSWORD 'replace-this-locally';
CREATE DATABASE crypto_forecasting OWNER crypto_app;
```

`CREATE DATABASE` must run outside a transaction block. Skip creation if the
intended role/database already exist; do not overwrite another database.
If the administrator password is unknown, consult the PostgreSQL administrator
or reset it using your normal local administration procedure.

Copy the example configuration without replacing an existing private file:

```powershell
Copy-Item .env.example .env
```

Only run that command if `.env` does not already exist. Edit `.env` locally:

```text
DATABASE_URL=postgresql+psycopg://YOUR_USER:YOUR_PASSWORD@localhost:5432/YOUR_DATABASE
FRONTEND_ORIGIN=http://localhost:3000
BINANCE_REST_URL=https://data-api.binance.vision
BINANCE_WEBSOCKET_URL=wss://data-stream.binance.vision
LIVE_MARKET_ENABLED=false
```

The placeholders above are examples, not credentials. URL-encode special
characters in database credentials before placing them in the connection URL.
Keep live collection disabled while preparing a reproducible training snapshot;
enable it for the demo after training.

## 3. Install dependencies and initialize

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm --prefix frontend install
.\.venv\Scripts\python.exe -m scripts.initialize_database
```

Initialization creates the app tables and supported assets. It does not create
the PostgreSQL server, database, login or password.

## 4. Collect data

```powershell
.\.venv\Scripts\python.exe -m scripts.backfill_candles --days 365
```

This downloads complete hourly candles and inserts missing records. Keep the
data snapshot fixed throughout the following training and evaluation runs:
adding new candles changes chronological splits and fitted scalers. Rerunning
the backfill safely preserves existing closed candles.

## 5. Train models

The forecast service needs artifacts for each selected target, partner and
horizon. A single example:

```powershell
.\.venv\Scripts\python.exe -m scripts.train_pairwise_pilot --target BTCUSDT --partner ETHUSDT --horizon 1
```

The command saves single, pair-without-relationship and pair-with-relationship
artifacts. For every supported directed pair and both horizons, run:

```powershell
$coins = @('BTCUSDT','ETHUSDT','BNBUSDT')
foreach ($target in $coins) {
    foreach ($partner in $coins) {
        if ($target -eq $partner) { continue }
        foreach ($horizon in @(1,4)) {
            .\.venv\Scripts\python.exe -m scripts.train_pairwise_pilot --target $target --partner $partner --horizon $horizon
            if ($LASTEXITCODE -ne 0) { throw "Pair training failed for $target / $partner / $horizon" }
            .\.venv\Scripts\python.exe -m scripts.train_baseline_pilot --target $target --partner $partner --horizon $horizon
            if ($LASTEXITCODE -ne 0) { throw "Baseline training failed for $target / $partner / $horizon" }
        }
    }
}
```

This is a substantial training job; do not assume a particular runtime.
Keep original artifacts and reports. Never load untrusted PyTorch or joblib
artifacts. Results from a new snapshot will not necessarily match older reports.

## 6. Evaluate

```powershell
.\.venv\Scripts\python.exe -m scripts.run_walk_forward
.\.venv\Scripts\python.exe -m scripts.complete_evaluation_report
.\.venv\Scripts\python.exe -m scripts.evaluate_pair_ablation
```

These commands compare chronological folds and a holdout, and save results
under `results/evaluation/`. Run each only after the previous command succeeds.
They require matching training artifacts and scaler/data boundaries. Check
return MAE, volatility MAE, direction accuracy and balanced accuracy against
simple baselines; do not select or tune models using the final holdout.
Prior project results have already been inspected and should not be described
as a fresh, untouched test after additional model selection.

## 7. Run locally

Set `LIVE_MARKET_ENABLED=true` in the private `.env` after training, then:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_demo.ps1
```

Open http://localhost:3000. The script prints process IDs for shutdown with
`Stop-Process -Id <PID>`. Start only one backend/live collector. API health:
http://localhost:8000/health. Live recovery may take time. Predictions require
recent, gap-free closed candles and matching trained artifacts.

Manual alternative, in two terminals:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host localhost --port 8000
# In a second terminal, from the project root:
npm --prefix frontend run dev
```

## 8. Test and demonstrate

```powershell
.\.venv\Scripts\python.exe -m pytest -q
npm --prefix frontend run build
.\.venv\Scripts\python.exe -m scripts.verify_web_flow
.\.venv\Scripts\python.exe -m scripts.verify_live_reconnect
```

The web-flow check creates a labelled account and prediction in the configured
database. The reconnect check uses Binance and may backfill closed candles.
Use a database intended for testing. In the browser, register, sign in, choose
a coin, generate a forecast, compare a partner, inspect history and sign out.
See `docs/demo-script.md` for the full demonstration.

## 9. Transfer or publish source safely

Before sharing, review the actual files: exclude `.env`, credentials, database
dumps, user accounts, private data, virtual environments, `node_modules`, and
test outputs. Model weights and evaluation reports may contain project data
and are not automatically safe or complete. Review and explicitly choose how
to transfer trusted artifacts, or retrain from public data.

Git is not initialized in the current workspace, so past commits and Git
history could not be audited. GitHub is source hosting, not automatic app
deployment. Do not publicly expose the current local-demo configuration.
The current `.gitignore` excludes several result formats, but does not
automatically exclude every model-weight format (such as `.pt` or `.joblib`).
Review staged files explicitly before committing; never assume all outputs are
ignored. Copy this folder and the project to a separate backup location if you
need protection against accidentally deleting the working project.

## 10. Accuracy work

See [MODEL_ACCURACY.md](MODEL_ACCURACY.md). For an isolated validation-only
experiment that does not change the running model:

```powershell
.\.venv\Scripts\python.exe -m project_handoff.accuracy_experiment --target BTCUSDT --partner ETHUSDT --horizon 1 --walk-forward
```

Reports are written under `project_handoff/experiments/`. Keep the test split
untouched during exploratory selection.
