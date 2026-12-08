# Coinfluence — Simple Windows Run Guide

Follow this guide in **Windows PowerShell**. Copy and run one command at a time. Wait for each command to finish before running the next one.

This guide assumes PostgreSQL is installed, the database and the root `.env` file are already configured, and the project files are on your computer.

> `.env` is a settings file. It does not need to be activated. The Python virtual environment is the **`.venv` folder**; the commands below use its Python directly, so activation is not required either.

## Part A: One-time setup

If you have already completed these steps successfully, go straight to **Part B**.

### 1. Open PowerShell in the project folder

Open PowerShell and paste:

```powershell
cd "D:\Chetan Sai\Clg Work\Projects\Final Year Project\Cryptocurrency Price Prediction"
```

Press Enter. All commands below assume this folder is open. If your project is in another location, replace the path above with that location.

### 2. Check PostgreSQL

```powershell
Get-Service postgresql-x64-19
```

Expected: **Running**. If it says **Stopped**, open PowerShell as Administrator and run:

```powershell
Start-Service postgresql-x64-19
```

The service name can be different on another computer; use that computer's PostgreSQL service name.

### 3. Check Python and Node.js

```powershell
py -3.13 --version
node --version
npm --version
```

Each command should display a version. The project uses Python 3.13 and Node.js; its CI uses Node.js 22. If Python 3.13 is installed but the `py` command cannot find it, use the full path to Python 3.13 for the next step.

On this computer, if `py -3.13 --version` says no Python was found, check:

```powershell
& "C:\Users\gdevi\AppData\Local\Programs\Python\Python313\python.exe" --version
```

### 4. Create the Python environment

Run this only when `.venv` has not already been created:

```powershell
py -3.13 -m venv .venv
```

If the `py` command cannot find Python on this computer, use this instead:

```powershell
& "C:\Users\gdevi\AppData\Local\Programs\Python\Python313\python.exe" -m venv .venv
```

If `.venv` already exists, skip this command and continue.

### 5. Install project packages

Run these two commands separately:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

```powershell
npm --prefix frontend install
```

Internet is required. Installation can take several minutes. If either command ends with an error, fix that error before continuing.

### 6. Initialize the database

Run once for a new project database:

```powershell
.\.venv\Scripts\python.exe -m scripts.initialize_database
```

This creates the project tables and supported assets in the database configured by `.env`; it does not create the PostgreSQL database or its password.

### 7. Prepare market data and models

If you already have historical candles and matching model files in `results/pairwise/`, keep them and go to Part B. You do not need to train again every time.

For a new empty database, download historical candles:

```powershell
.\.venv\Scripts\python.exe -m scripts.backfill_candles --days 365
```

This needs internet and may take time. For consistent training, keep `LIVE_MARKET_ENABLED=false` while backfilling and training; set it back to `true` after training.

If model files are missing, this command trains one example: BTC target, ETH partner and a 1-hour horizon.

```powershell
.\.venv\Scripts\python.exe -m scripts.train_pairwise_pilot --target BTCUSDT --partner ETHUSDT --horizon 1
```

Other coin/partner/horizon choices need their own matching trained artifacts. Full training and evaluation commands are in [README.md](README.md#installation). Training can take considerable time; a fresh Git clone does not include the local `results/` folder.

## Part B: Start the project each time

### 1. Start PostgreSQL

Check that the PostgreSQL service is **Running** as shown in Part A, step 2.

### 2. Open PowerShell in the project folder

```powershell
cd "D:\Chetan Sai\Clg Work\Projects\Final Year Project\Cryptocurrency Price Prediction"
```

### 3. Start the backend and frontend

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_demo.ps1
```

Expected output includes:

```text
Database connection OK
Backend PID: ...; frontend PID: ...
Open http://localhost:3000
```

The IDs will be different on your computer. Keep a note of both IDs if you want to stop the project later. Startup takes a few seconds.

### 4. Open the app

Open a browser and enter:

**http://localhost:3000**

The script starts the services; it does not open the browser automatically. Register or log in, choose a coin, generate a forecast and view the results.

Optional backend check: open **http://localhost:8000/health**. When the backend is ready, it should show JSON containing `"status":"ok"`.

### 5. Stop the app

Use the two process IDs printed in step 3. For example, if the script prints IDs 1111 and 2222, run:

```powershell
Stop-Process -Id 1111
Stop-Process -Id 2222
```

Replace those numbers with your actual IDs. PostgreSQL can remain running.

## If something goes wrong

- **Database check failed:** Make sure PostgreSQL is running and the existing `.env` database details are correct. Do not share your password.
- **Python environment or package missing:** Complete Part A, steps 3–5. If `.venv` is incomplete or broken, it may need to be recreated and dependencies reinstalled.
- **Port 3000 or 8000 is already in use:** A previous frontend or backend may still be running. Stop the correct process, or use the existing app if it is already running.
- **Page does not open immediately:** Wait a few seconds and check the backend health link. The startup script starts processes asynchronously.
- **No forecast:** Check that the selected coin, partner and horizon have matching model files and that recent closed market candles are available.
- **Live market disconnected:** Check your internet connection, Binance endpoints and `LIVE_MARKET_ENABLED=true` in `.env`; restart the backend after changing it.

## Optional: Run tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests
npm --prefix frontend run build
```

Predictions are experimental and should not be used as financial advice.
