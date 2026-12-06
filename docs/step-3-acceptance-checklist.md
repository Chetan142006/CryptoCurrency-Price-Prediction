# Step 3 Acceptance Checklist

- [x] SQLAlchemy, Alembic, and PostgreSQL driver dependencies are declared.
- [x] The schema defines users, sessions, assets, candles, features, pairs,
  pairwise metrics, model versions, predictions, watchlists, and preferences.
- [x] Candle and asset uniqueness constraints are defined.
- [x] Pair canonical-order and prediction-time constraints are defined.
- [x] BTCUSDT, ETHUSDT, and BNBUSDT have repeat-safe seed data.
- [x] Database initialization script is available.
- [x] Initial Alembic migration entry point is available.
- [x] Schema and seed behavior pass isolated automated tests.

## Verification record

- `tests/test_database_foundation.py` and `tests/test_backend_settings.py`:
  5 passed.
- Schema was tested with temporary SQLite because it validates table metadata and
  constraints without requiring external infrastructure.

## Pending local action

PostgreSQL is not installed on this computer, so a live PostgreSQL connection
cannot be verified until it is installed and a local database is created. The
required commands are documented in `docs/demo-setup.md` and
`project_handoff/README.md`.
