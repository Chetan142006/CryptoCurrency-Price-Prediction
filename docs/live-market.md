# Local live market service

The FastAPI process can maintain one Binance market-data WebSocket for BTCUSDT,
ETHUSDT and BNBUSDT hourly candles. It keeps the current forming candle in
memory and stores completed candles in PostgreSQL. After a disconnect it
reconnects and uses the configured Binance REST endpoint to recover missed closed
candles. Historical closed candles are never overwritten.

## Start locally

In the private `.env` file set:

```text
BINANCE_REST_URL=https://data-api.binance.vision
BINANCE_WEBSOCKET_URL=wss://data-stream.binance.vision
LIVE_MARKET_ENABLED=true
```

Start PostgreSQL, then start exactly one collector process:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app
```

After logging in through the API, open `http://localhost:8000/market/live` to view connection status and the latest
hourly candle for each symbol. `close` on an open candle is its latest traded
price, and `event_time` shows its freshness. During a disconnect, old data stays
visible with `reconnecting` status; it should not be presented as live.

Stop the server using Ctrl+C. When disabled, the endpoint reports `disabled`.

This authenticated endpoint is for local diagnostics. Browser push and the web
dashboard are later steps. Use one backend process only: each
process has its own in-memory snapshot and starts its own collector.

## Reconnect verification

`python -m scripts.verify_live_reconnect` opens a dedicated Binance connection,
forces one controlled disconnect, and verifies reconnection, repeated recovery,
and fresh updates from all three assets. It may backfill missing closed candles
into the configured database. The automated live-market tests independently
check missing-candle recovery and repeat-safe insertion with an isolated test
database and simulated exchange responses.
