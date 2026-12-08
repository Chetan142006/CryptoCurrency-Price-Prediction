## Part A: One-time setup
Open PowerShell and paste:

```powershell
cd "D:\Chetan Sai\Clg Work\Projects\Final Year Project\Cryptocurrency Price Prediction"
```
### 2. Check PostgreSQL

```powershell
Get-Service postgresql-x64-19
```

Expected: **Running**. If it says **Stopped**, open PowerShell as Administrator and run:

```powershell
Start-Service postgresql-x64-19
```
### 3. Check Python and Node.js

```powershell
py -3.13 --version
node --version
npm --version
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

Internet is required.
### 6. Initialize the database

Run once for a new project database:

```powershell
.\.venv\Scripts\python.exe -m scripts.initialize_database
```
### 7. Prepare market data and models
For a new empty database, download historical candles:

```powershell
.\.venv\Scripts\python.exe -m scripts.backfill_candles --days 365
```

If model files are missing, this command trains one example: BTC target, ETH partner and a 1-hour horizon.

```powershell
.\.venv\Scripts\python.exe -m scripts.train_pairwise_pilot --target BTCUSDT --partner ETHUSDT --horizon 1
```



## Part B: Start the project each time
### 1. Start the PostgreSQL service

### 2. Open the Python Environment

### 3. Start the backend and Frontend Server
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_demo.ps1
```
### 4. Open the app

Open a browser and enter:

**http://localhost:3000**