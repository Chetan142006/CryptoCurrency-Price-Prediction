# PostgreSQL Local Setup

## What Step 3 provides

The application now has a tested schema, SQLAlchemy models, an Alembic migration
entry point, and a script that creates the tables and seeds BTC, ETH, and BNB.

## One local prerequisite

PostgreSQL itself is not installed on this computer yet. Install PostgreSQL 16
or newer, create a local database/user, then put the real connection value in
`.env`.

Example `.env` value:

```text
DATABASE_URL=postgresql+psycopg://crypto_app:your_password@localhost:5432/crypto_forecasting
```

Do not commit this password.

## Initialise the database

From the project root, after PostgreSQL is running:

```powershell
.\.venv\Scripts\python.exe -m scripts.initialize_database
```

Expected result:

```text
Database tables created and BTC, ETH, BNB seed assets are ready.
```

## Tables created

- users and user_sessions
- assets and market_candles
- technical_features
- asset_pairs and pairwise_metrics
- model_versions and predictions
- user_watchlists and user_preferences

## Safety checks

- Market candles cannot repeat the same asset, interval, and open time.
- Asset symbols are unique.
- Asset pairs use canonical ordering to prevent duplicate reversed pairs.
- Predictions cannot have a target time earlier than their request time.
