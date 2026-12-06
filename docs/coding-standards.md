# Coding Standards and Step Verification

## Readability rules

- Use English, descriptive names: `target_asset`, `closed_candle`, and
  `prediction_horizon_hours`, not `x`, `tmp`, or `data1`.
- Keep one module responsible for one area of the system.
- Keep each function focused on one visible job.
- Prefer explicit steps over compressed or clever expressions.
- Use type hints for public functions and API models.
- Write concise docstrings for public classes and functions.
- Explain *why* in comments only when the code itself cannot make the decision
  clear.
- Avoid hidden global state and unexplained constants.
- Do not introduce a helper function unless it removes meaningful duplication or
  makes the caller easier to understand.

## Data and model rules

- Never shuffle time-series data for primary evaluation.
- Never fit a scaler using validation or test data.
- Never use a forming candle as model input.
- Name a predicted value by what it is: `predicted_return`, not `price`, when
  the target is a return.
- Keep raw market data, derived features, targets, and predictions separate.
- Store all timestamps in UTC.

## Verification gate for every implementation step

Before proceeding to the next step, record:

1. The purpose of the completed change.
2. Files created or changed.
3. Automated tests run and their result.
4. A manual acceptance check.
5. Known limitations or a decision that remains open.

No next step begins while a required check fails.

## Review checklist

- Can a new student explain the file's purpose after reading its first section?
- Do names reveal the input, output, and responsibility?
- Is the error message useful to a person using the system?
- Is the behavior covered by a focused test?
- Does the code preserve chronological integrity and user-data security?
