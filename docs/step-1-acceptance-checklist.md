# Step 1 Acceptance Checklist

- [x] Final objective covers individual and two-coin forecasting.
- [x] BTC, ETH, and BNB are the Version 1 supported assets.
- [x] Users can choose any two different supported assets.
- [x] Outputs include future price, return, direction, and volatility.
- [x] Required horizons are 1 hour and 4 hours; 24 hours is optional.
- [x] Binance is the primary provider.
- [x] Closed candles are used for modelling; forming candles are display-only.
- [x] Local demonstration is the first delivery target.
- [x] The system stores model versions, predictions, and later actual outcomes.
- [x] Authentication is email/password only in Version 1.
- [x] The website pages and architecture are documented.
- [x] Readability, fairness, and verification rules are documented.

## Deferred decisions

- The exact frontend implementation is selected when Step 12 begins. The default
  recommendation is React with Next.js and TypeScript.
- The exact PostgreSQL migration library is selected in Step 3 after the backend
  structure is created in Step 2.
