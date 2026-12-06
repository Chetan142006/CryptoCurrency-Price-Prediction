# Backend API: Step 11 progress

The local API currently supports:

- `POST /api/auth/register`: create an email/password account.
- `POST /api/auth/login`: start a persistent, revocable session.
- `GET /api/auth/me`: inspect the current session.
- `POST /api/auth/logout`: revoke the current session.
- `GET /api/market/assets`: list supported assets.
- `GET /api/market/candles/{symbol}`: read recent closed hourly candles.
- `GET /api/market/relationships?target=BTCUSDT&partner=ETHUSDT&window=48`:
  calculate a return correlation using aligned closed candles.
- `GET /api/predictions/history`: read only the logged-in user's stored history.
- `POST /api/predictions/forecast`: create an experimental single-coin or pair forecast.
- `POST /api/predictions/settle`: immediately check the current user's matured forecasts.
- `GET`, `POST`, and `DELETE` on `/api/watchlist`: manage a user's assets and pairs.
- `GET` and `POST` on `/api/preferences`: manage theme and default asset.
- `GET /market/live`: authenticated local live-market snapshot.

These endpoints use the existing PostgreSQL tables. Passwords are stored with
scrypt hashes; session cookies are HttpOnly and SameSite=Strict. Browser
mutations with an Origin header must match the configured frontend origin.
HTTPS secure cookies are enabled when `APP_ENV=production`. The login rate limit
is in-memory and per-process: it is only a local-demo safeguard, not a
production distributed rate limiter.

Forecasts load only locally generated matching pairwise artifacts and use their
saved feature order and scalers. For a single forecast, the partner may be
omitted and is selected for dataset compatibility; its features are not supplied
to the single-coin model. Forecast timestamps are based on the most recent closed
hourly candle, and stale or gapped data is rejected. A background worker checks
pending forecasts every 60 seconds and fills actual outcomes only when every
future candle for the horizon is present and closed.

These predictions are experimental. Model versions have weak observed accuracy
and are not investment advice. Use the same hostname, such as `localhost`, for
the frontend and backend during local development so SameSite cookies work.
The browser website and end-to-end browser validation are Step 12. Do not expose
this local configuration publicly without a production security review,
distributed rate limiting, HTTPS, and deployment-specific CSRF review.
