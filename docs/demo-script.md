# College demo script

1. Start PostgreSQL and the application using [setup](demo-setup.md). Wait for
   Live Market to show connected. If it is disconnected, explain that the
   stored closed candles are historical and do not present them as live.
2. Register a demo account, sign in, and choose BTC in Market Explorer. Show
   hourly candles, volume and a time range.
3. Open Forecast, select a coin and horizon, and generate a single-coin
   forecast. Explain the price, return, direction and volatility fields.
4. Choose a partner and run the pair forecast. In Coin Relationships, show
   the rolling return correlation and returns comparison.
5. Open Prediction History. An actual outcome remains pending until the
   horizon has passed and every required closed candle is available.
6. Open Model Evaluation and compare persistence, single-coin, pair without
   relationships, pair with relationships and gradient boosting. Use the same
   target, partner, horizon and holdout when comparing.
7. Show watchlist and preferences; log out.

Forecasts are experimental research estimates, not investment advice. The
saved evaluation covers one year and one seed; results do not establish future
performance or statistical significance.
