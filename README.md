# Cross-Coin Relational Multi-Task Forecasting for Cryptocurrency Markets

This repository implements a research-oriented cryptocurrency forecasting workflow focused on:

- multi-task forecasting of price, direction, and volatility
- cross-coin relational information using rolling correlations
- correlation-aware attention over multiple assets
- modular data pipelines, reproducible experiments, and evaluation

## Project status

This is an active research project in its early implementation phase.

## Structure

- `src/` — reusable Python modules
- `data/` — raw and processed datasets
- `notebooks/` — exploratory and experimental notebooks
- `tests/` — unit tests for data and model components
- `results/` — tables, figures, and logs
- `configs/` — training and model configurations

## Environment

The repository includes a Python 3.13 virtual environment. From PowerShell, run:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run the synthetic experiment first:

```powershell
.\.venv\Scripts\python.exe -m src.training.run_experiment
```

This command loads `configs/baseline.yaml`, applies the configured seed, writes
the experiment log to `results/logs/`, saves model checkpoints to
`results/checkpoints/`, and reports both validation and final chronological
test metrics.

For a small quick run:

```powershell
.\.venv\Scripts\python.exe -m src.training.run_experiment --samples 50 --epochs 1
```

The real Binance experiment can be started with:

```powershell
.\.venv\Scripts\python.exe -m src.training.run_real_experiment
```

The real-data command requires network access to Binance's public API.

## Implementation status

The foundation is now implemented: configuration loading, deterministic
seeding, experiment logging, checkpoint persistence, and final test-set
evaluation. The remaining research deliverables are being added in phases:
EDA, stronger baselines, ablations, walk-forward robustness, interpretation,
and serving.

## Research workflow

### Historical collection and quality reports

The collector supports bounded pagination, retry with exponential backoff,
UTC candle timestamps, de-duplication, missing-candle filling, and outlier
clipping:

```python
from binance.client import Client
from src.data.real_data_pipeline import RealMarketDataPipeline

pipeline = RealMarketDataPipeline(client=Client())
frame = pipeline.collect_multiple_symbols(
    ["BTCUSDT", "ETHUSDT", "BNBUSDT"],
    interval="1h",
    limit=1000,
    pages=10,
    quality_report_dir="results/quality",
)
```

### EDA

Open [notebooks/eda.ipynb](./notebooks/eda.ipynb) after collecting
`results/binance_ohlcv.csv`. Reusable report generation is also available:

```python
from src.analysis.eda import create_eda_report
create_eda_report(frame, "results/eda")
```

### Baselines, ablations, and robustness

The reusable analysis modules provide persistence, moving-average, and
scikit-learn histogram gradient-boosting baselines, plus neural ablations and
walk-forward persistence evaluation:

```python
from src.analysis.experiments import run_ablation_suite, walk_forward_evaluate
from src.analysis.baselines import gradient_boosting_baseline
```

All comparisons must use the same chronological split and report MAE, RMSE,
R², and directional metrics. Do not tune on the final test segment.

### Interpretation

`src.analysis.interpretation` summarizes relational attention weights and
provides a deterministic permutation-importance helper for fitted predictors.

### API and dashboard

Install dependencies and start the API:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn api.app:app --reload
```

The API exposes `GET /health` and `POST /predict`. Configure
`MODEL_CHECKPOINT`, `MODEL_INPUT_DIM`, and `MODEL_HIDDEN_DIM` if the default
checkpoint settings do not match the trained model.

Start the dashboard with:

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

The dashboard reads experiment JSON and market CSV files and visualizes
metrics and close-price history.

### Inference and deployment

The inference service loads a checkpoint and validates a
`(sequence_length, feature_count)` input:

```python
from src.deployment.inference import MultiTaskPredictor
predictor = MultiTaskPredictor("results/checkpoints/multitask.pt", input_dim=3)
prediction = predictor.predict(sequence)
```

## Planned implementation order

1. Research and feasibility audit
2. Repository and environment setup
3. Market data collection
4. Data validation and preprocessing
5. Feature engineering
6. EDA
7. Target generation
8. Sequence construction
9. Baselines
10. Multi-task model
11. Rolling correlation and relational attention
12. Full model and ablations
13. Robustness and interpretation
14. API and dashboard

## Core rules

- No random time-series splits for primary experiments
- No test-set leakage
- No unsupported novelty claims
- Every experiment must be reproducible and clearly documented
