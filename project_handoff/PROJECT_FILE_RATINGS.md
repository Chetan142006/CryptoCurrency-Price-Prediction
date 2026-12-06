# Project folder and file importance audit

Ratings: **1 = Important**, **2 = Necessary / retain**, **3 = Not necessary (regenerable cache)**.

Scope: existing local forecasting app, full model/research workflow, college demo and handover. Ratings reflect inspected paths, not proof that a file is never used. A folder rating does not authorize deleting a parent with mixed contents.

## Before deleting anything

- Rating 3 is restricted to regenerable caches listed below. Stop the local backend, frontend and tests before deleting caches. Deleting a cache is not reversible, although tools can regenerate it.
- PostgreSQL is an external database and is not represented by these files; do not delete a database or data directory based on this report.
- `.env` contains private configuration: keep locally, do not share. There is no Git metadata in this folder; do not assume deleted content is recoverable via Git.
- `results/pairwise` contains trained models used for prediction. The latest completed evaluation JSON is loaded by the evaluation page. Preserve both; old research artifacts are retained under rating 2 rather than assumed disposable.
- `.venv` and `frontend/node_modules` are regenerable but rated 2: deleting either breaks the current local environment until dependencies are reinstalled. `frontend/dist` is likewise retained because it can be used as a built frontend.
- Third-party dependency files and generated build files inherit their parent rating; individual package internals were not reviewed as user-authored files.

## Rating 3 — regenerable caches only

- `.pytest_cache/` — pytest cache.
- `api/__pycache__/` — Python bytecode cache.
- `backend/__pycache__/` — Python bytecode cache.
- `backend/app/__pycache__/` — Python bytecode cache.
- `backend/app/core/__pycache__/` — Python bytecode cache.
- `backend/app/db/__pycache__/` — Python bytecode cache.
- `dashboard/__pycache__/` — Python bytecode cache.
- `src/__pycache__/` — Python bytecode cache.
- `src/analysis/__pycache__/` — Python bytecode cache.
- `src/data/__pycache__/` — Python bytecode cache.
- `src/deployment/__pycache__/` — Python bytecode cache.
- `src/features/__pycache__/` — Python bytecode cache.
- `src/models/__pycache__/` — Python bytecode cache.
- `src/training/__pycache__/` — Python bytecode cache.
- `scripts/__pycache__/` — Python bytecode cache.
- `tests/__pycache__/` — Python bytecode cache.
- `project_handoff/__pycache__/` — Python bytecode cache.
- `frontend/node_modules/.vite/` — Vite optimized dependency cache (stop Vite first).

## Folder ratings

| Rating | Folder |
|---|---|
| 2 | `api/` |
| 1 | `backend/` |
| 1 | `backend/app/` |
| 1 | `backend/app/core/` |
| 1 | `backend/app/db/` |
| 2 | `configs/` |
| 2 | `dashboard/` |
| 2 | `data/` |
| 2 | `data/raw/` |
| 2 | `docs/` |
| 1 | `frontend/` |
| 1 | `frontend/src/` |
| 2 | `migrations/` |
| 2 | `migrations/versions/` |
| 2 | `notebooks/` |
| 2 | `project_handoff/` |
| 2 | `project_handoff/experiments/` |
| 2 | `results/` |
| 2 | `results/checkpoints/` |
| 2 | `results/evaluation/` |
| 2 | `results/evaluation/20261205T155133632951Z/` |
| 1 | `results/evaluation/20261206T032650863450Z/` |
| 2 | `results/logs/` |
| 1 | `results/pairwise/` |
| 1 | `results/pairwise/20261205T151829203858Z/` |
| 1 | `results/pairwise/20261205T152239997836Z/` |
| 1 | `results/pairwise/20261205T152258840360Z/` |
| 1 | `results/pairwise/20261205T152317409415Z/` |
| 1 | `results/pairwise/20261205T152335773658Z/` |
| 1 | `results/pairwise/20261205T152354123164Z/` |
| 1 | `results/pairwise/20261205T152412518496Z/` |
| 1 | `results/pairwise/20261205T152430542890Z/` |
| 1 | `results/pairwise/20261205T152448651848Z/` |
| 1 | `results/pairwise/20261205T152506584712Z/` |
| 1 | `results/pairwise/20261205T152524170828Z/` |
| 1 | `results/pairwise/20261205T152543033825Z/` |
| 1 | `results/pairwise/20261205T152600744266Z/` |
| 2 | `results/pilots/` |
| 2 | `results/pilots/20261205T150627112591Z/` |
| 2 | `results/pilots/20261205T151111382010Z/` |
| 2 | `results/pilots/20261205T151126333554Z/` |
| 2 | `results/pilots/20261205T151142118171Z/` |
| 2 | `results/pilots/20261205T151156972412Z/` |
| 2 | `results/pilots/20261205T151212019000Z/` |
| 2 | `results/pilots/20261205T151227241269Z/` |
| 2 | `results/pilots/20261205T151302625355Z/` |
| 2 | `results/pilots/20261205T151317280644Z/` |
| 2 | `results/pilots/20261205T151334911347Z/` |
| 2 | `results/pilots/20261205T151349631523Z/` |
| 2 | `results/pilots/20261205T151404415779Z/` |
| 2 | `results/pilots/20261205T151419229260Z/` |
| 2 | `scripts/` |
| 1 | `src/` |
| 1 | `src/analysis/` |
| 1 | `src/data/` |
| 1 | `src/deployment/` |
| 1 | `src/features/` |
| 1 | `src/models/` |
| 1 | `src/training/` |
| 2 | `tests/` |
| 2 | `.venv/` (third-party environment; individual files inherit rating 2) |
| 2 | `frontend/node_modules/` (dependencies; individual files inherit rating 2 except `.vite/` cache) |
| 2 | `frontend/dist/` (generated build; individual files inherit rating 2) |

## File ratings

Every non-cache, project-owned file found by the audit is listed below. Excluded dependency/build internals inherit the folder rating above.

| Rating | File |
|---|---|
| 1 | `.env` |
| 1 | `.env.example` |
| 1 | `.gitignore` |
| 2 | `alembic.ini` |
| 2 | `api/__init__.py` |
| 2 | `api/app.py` |
| 1 | `backend/__init__.py` |
| 1 | `backend/app/__init__.py` |
| 1 | `backend/app/auth.py` |
| 1 | `backend/app/core/__init__.py` |
| 1 | `backend/app/core/settings.py` |
| 1 | `backend/app/db/__init__.py` |
| 1 | `backend/app/db/models.py` |
| 1 | `backend/app/db/seed.py` |
| 1 | `backend/app/db/session.py` |
| 1 | `backend/app/live_market.py` |
| 1 | `backend/app/main.py` |
| 1 | `backend/app/market_api.py` |
| 1 | `backend/app/prediction_api.py` |
| 2 | `configs/baseline.yaml` |
| 2 | `dashboard/__init__.py` |
| 2 | `dashboard/app.py` |
| 2 | `data/raw/.gitkeep` |
| 2 | `docs/architecture.md` |
| 2 | `docs/backend-api-progress.md` |
| 2 | `docs/coding-standards.md` |
| 2 | `docs/database-local-setup.md` |
| 2 | `docs/demo-results.md` |
| 2 | `docs/demo-script.md` |
| 2 | `docs/demo-setup.md` |
| 2 | `docs/live-market.md` |
| 2 | `docs/local-development.md` |
| 2 | `docs/LOGO.jpg` |
| 2 | `docs/step-1-acceptance-checklist.md` |
| 2 | `docs/step-13-test-report.md` |
| 2 | `docs/step-2-acceptance-checklist.md` |
| 2 | `docs/step-3-acceptance-checklist.md` |
| 1 | `frontend/index.html` |
| 1 | `frontend/package-lock.json` |
| 1 | `frontend/package.json` |
| 2 | `frontend/README.md` |
| 1 | `frontend/src/api.js` |
| 1 | `frontend/src/App.jsx` |
| 1 | `frontend/src/main.jsx` |
| 1 | `frontend/src/ResearchPages.jsx` |
| 1 | `frontend/src/styles.css` |
| 1 | `frontend/vite.config.js` |
| 2 | `migrations/env.py` |
| 2 | `migrations/versions/0001_initial_schema.py` |
| 2 | `notebooks/eda.ipynb` |
| 2 | `PRD.md` |
| 2 | `project_handoff/accuracy_experiment.py` |
| 2 | `project_handoff/experiments/validation_20261206T043759524656Z.json` |
| 2 | `project_handoff/experiments/validation_20261206T043927153402Z.json` |
| 2 | `project_handoff/MODEL_ACCURACY.md` |
| 2 | `project_handoff/PROJECT_FILE_RATINGS.md` |
| 2 | `project_handoff/README.md` |
| 2 | `README.md` |
| 1 | `requirements.txt` |
| 2 | `results/binance_ohlcv.csv` |
| 2 | `results/checkpoints/multitask.pt` |
| 2 | `results/checkpoints/relational_multitask.pt` |
| 2 | `results/checkpoints/single_task_price.pt` |
| 2 | `results/evaluation/20261205T155133632951Z/complete_evaluation.json` |
| 2 | `results/evaluation/20261205T155133632951Z/walk_forward.json` |
| 1 | `results/evaluation/20261206T032650863450Z/complete_evaluation.json` |
| 2 | `results/logs/synthetic_experiment.json` |
| 1 | `results/pairwise/20261205T151829203858Z/pair_with_relationship.pt` |
| 2 | `results/pairwise/20261205T151829203858Z/pair_without_relationship.pt` |
| 2 | `results/pairwise/20261205T151829203858Z/report.json` |
| 1 | `results/pairwise/20261205T151829203858Z/single.pt` |
| 1 | `results/pairwise/20261205T152239997836Z/pair_with_relationship.pt` |
| 2 | `results/pairwise/20261205T152239997836Z/pair_without_relationship.pt` |
| 2 | `results/pairwise/20261205T152239997836Z/report.json` |
| 1 | `results/pairwise/20261205T152239997836Z/single.pt` |
| 1 | `results/pairwise/20261205T152258840360Z/pair_with_relationship.pt` |
| 2 | `results/pairwise/20261205T152258840360Z/pair_without_relationship.pt` |
| 2 | `results/pairwise/20261205T152258840360Z/report.json` |
| 1 | `results/pairwise/20261205T152258840360Z/single.pt` |
| 1 | `results/pairwise/20261205T152317409415Z/pair_with_relationship.pt` |
| 2 | `results/pairwise/20261205T152317409415Z/pair_without_relationship.pt` |
| 2 | `results/pairwise/20261205T152317409415Z/report.json` |
| 1 | `results/pairwise/20261205T152317409415Z/single.pt` |
| 1 | `results/pairwise/20261205T152335773658Z/pair_with_relationship.pt` |
| 2 | `results/pairwise/20261205T152335773658Z/pair_without_relationship.pt` |
| 2 | `results/pairwise/20261205T152335773658Z/report.json` |
| 1 | `results/pairwise/20261205T152335773658Z/single.pt` |
| 1 | `results/pairwise/20261205T152354123164Z/pair_with_relationship.pt` |
| 2 | `results/pairwise/20261205T152354123164Z/pair_without_relationship.pt` |
| 2 | `results/pairwise/20261205T152354123164Z/report.json` |
| 1 | `results/pairwise/20261205T152354123164Z/single.pt` |
| 1 | `results/pairwise/20261205T152412518496Z/pair_with_relationship.pt` |
| 2 | `results/pairwise/20261205T152412518496Z/pair_without_relationship.pt` |
| 2 | `results/pairwise/20261205T152412518496Z/report.json` |
| 1 | `results/pairwise/20261205T152412518496Z/single.pt` |
| 1 | `results/pairwise/20261205T152430542890Z/pair_with_relationship.pt` |
| 2 | `results/pairwise/20261205T152430542890Z/pair_without_relationship.pt` |
| 2 | `results/pairwise/20261205T152430542890Z/report.json` |
| 1 | `results/pairwise/20261205T152430542890Z/single.pt` |
| 1 | `results/pairwise/20261205T152448651848Z/pair_with_relationship.pt` |
| 2 | `results/pairwise/20261205T152448651848Z/pair_without_relationship.pt` |
| 2 | `results/pairwise/20261205T152448651848Z/report.json` |
| 1 | `results/pairwise/20261205T152448651848Z/single.pt` |
| 1 | `results/pairwise/20261205T152506584712Z/pair_with_relationship.pt` |
| 2 | `results/pairwise/20261205T152506584712Z/pair_without_relationship.pt` |
| 2 | `results/pairwise/20261205T152506584712Z/report.json` |
| 1 | `results/pairwise/20261205T152506584712Z/single.pt` |
| 1 | `results/pairwise/20261205T152524170828Z/pair_with_relationship.pt` |
| 2 | `results/pairwise/20261205T152524170828Z/pair_without_relationship.pt` |
| 2 | `results/pairwise/20261205T152524170828Z/report.json` |
| 1 | `results/pairwise/20261205T152524170828Z/single.pt` |
| 1 | `results/pairwise/20261205T152543033825Z/pair_with_relationship.pt` |
| 2 | `results/pairwise/20261205T152543033825Z/pair_without_relationship.pt` |
| 2 | `results/pairwise/20261205T152543033825Z/report.json` |
| 1 | `results/pairwise/20261205T152543033825Z/single.pt` |
| 1 | `results/pairwise/20261205T152600744266Z/pair_with_relationship.pt` |
| 2 | `results/pairwise/20261205T152600744266Z/pair_without_relationship.pt` |
| 2 | `results/pairwise/20261205T152600744266Z/report.json` |
| 1 | `results/pairwise/20261205T152600744266Z/single.pt` |
| 2 | `results/pilots/20261205T150627112591Z/report.json` |
| 2 | `results/pilots/20261205T150627112591Z/single_coin_lstm.pt` |
| 2 | `results/pilots/20261205T151111382010Z/gradient_boosting.joblib` |
| 2 | `results/pilots/20261205T151111382010Z/report.json` |
| 2 | `results/pilots/20261205T151111382010Z/single_coin_lstm.pt` |
| 2 | `results/pilots/20261205T151126333554Z/gradient_boosting.joblib` |
| 2 | `results/pilots/20261205T151126333554Z/report.json` |
| 2 | `results/pilots/20261205T151126333554Z/single_coin_lstm.pt` |
| 2 | `results/pilots/20261205T151142118171Z/gradient_boosting.joblib` |
| 2 | `results/pilots/20261205T151142118171Z/report.json` |
| 2 | `results/pilots/20261205T151142118171Z/single_coin_lstm.pt` |
| 2 | `results/pilots/20261205T151156972412Z/gradient_boosting.joblib` |
| 2 | `results/pilots/20261205T151156972412Z/report.json` |
| 2 | `results/pilots/20261205T151156972412Z/single_coin_lstm.pt` |
| 2 | `results/pilots/20261205T151212019000Z/gradient_boosting.joblib` |
| 2 | `results/pilots/20261205T151212019000Z/report.json` |
| 2 | `results/pilots/20261205T151212019000Z/single_coin_lstm.pt` |
| 2 | `results/pilots/20261205T151227241269Z/gradient_boosting.joblib` |
| 2 | `results/pilots/20261205T151227241269Z/report.json` |
| 2 | `results/pilots/20261205T151227241269Z/single_coin_lstm.pt` |
| 2 | `results/pilots/20261205T151302625355Z/gradient_boosting.joblib` |
| 2 | `results/pilots/20261205T151302625355Z/report.json` |
| 2 | `results/pilots/20261205T151302625355Z/single_coin_lstm.pt` |
| 2 | `results/pilots/20261205T151317280644Z/gradient_boosting.joblib` |
| 2 | `results/pilots/20261205T151317280644Z/report.json` |
| 2 | `results/pilots/20261205T151317280644Z/single_coin_lstm.pt` |
| 2 | `results/pilots/20261205T151334911347Z/gradient_boosting.joblib` |
| 2 | `results/pilots/20261205T151334911347Z/report.json` |
| 2 | `results/pilots/20261205T151334911347Z/single_coin_lstm.pt` |
| 2 | `results/pilots/20261205T151349631523Z/gradient_boosting.joblib` |
| 2 | `results/pilots/20261205T151349631523Z/report.json` |
| 2 | `results/pilots/20261205T151349631523Z/single_coin_lstm.pt` |
| 2 | `results/pilots/20261205T151404415779Z/gradient_boosting.joblib` |
| 2 | `results/pilots/20261205T151404415779Z/report.json` |
| 2 | `results/pilots/20261205T151404415779Z/single_coin_lstm.pt` |
| 2 | `results/pilots/20261205T151419229260Z/gradient_boosting.joblib` |
| 2 | `results/pilots/20261205T151419229260Z/report.json` |
| 2 | `results/pilots/20261205T151419229260Z/single_coin_lstm.pt` |
| 2 | `results/real_binance_experiment.json` |
| 1 | `scripts/backfill_candles.py` |
| 1 | `scripts/complete_evaluation_report.py` |
| 1 | `scripts/evaluate_pair_ablation.py` |
| 1 | `scripts/initialize_database.py` |
| 2 | `scripts/README.md` |
| 1 | `scripts/run_walk_forward.py` |
| 1 | `scripts/start_demo.ps1` |
| 1 | `scripts/train_baseline_pilot.py` |
| 1 | `scripts/train_pairwise_pilot.py` |
| 2 | `scripts/ui_test_server.py` |
| 2 | `scripts/verify_live_market.py` |
| 2 | `scripts/verify_live_reconnect.py` |
| 2 | `scripts/verify_pairwise_runs.py` |
| 2 | `scripts/verify_prediction_inference.py` |
| 2 | `scripts/verify_step5.py` |
| 2 | `scripts/verify_step6.py` |
| 2 | `scripts/verify_web_flow.py` |
| 1 | `src/__init__.py` |
| 1 | `src/analysis/__init__.py` |
| 1 | `src/analysis/baselines.py` |
| 1 | `src/analysis/eda.py` |
| 1 | `src/analysis/experiments.py` |
| 1 | `src/analysis/interpretation.py` |
| 1 | `src/data/__init__.py` |
| 1 | `src/data/binance_client.py` |
| 1 | `src/data/market_pipeline.py` |
| 1 | `src/data/preprocessing.py` |
| 1 | `src/data/quality_report.py` |
| 1 | `src/data/real_data_pipeline.py` |
| 1 | `src/data/validation.py` |
| 1 | `src/deployment/__init__.py` |
| 1 | `src/deployment/inference.py` |
| 1 | `src/features/pairwise.py` |
| 1 | `src/features/rolling_correlation.py` |
| 1 | `src/features/targets.py` |
| 1 | `src/features/technical_indicators.py` |
| 1 | `src/models/__init__.py` |
| 1 | `src/models/baseline.py` |
| 1 | `src/models/full_relational_model.py` |
| 1 | `src/models/multitask.py` |
| 1 | `src/models/pairwise_multitask.py` |
| 1 | `src/models/relational_attention.py` |
| 1 | `src/training/__init__.py` |
| 1 | `src/training/baseline_preparation.py` |
| 1 | `src/training/checkpoints.py` |
| 1 | `src/training/configuration.py` |
| 1 | `src/training/dataset_builder.py` |
| 1 | `src/training/evaluation.py` |
| 1 | `src/training/experiment_runner.py` |
| 1 | `src/training/experiment_tracker.py` |
| 1 | `src/training/model_artifact.py` |
| 1 | `src/training/paired_dataset.py` |
| 1 | `src/training/robust_evaluation.py` |
| 1 | `src/training/run_experiment.py` |
| 1 | `src/training/run_real_experiment.py` |
| 1 | `src/training/trainer.py` |
| 2 | `tests/test_auth_api.py` |
| 2 | `tests/test_backend_settings.py` |
| 2 | `tests/test_backfill_candles.py` |
| 2 | `tests/test_baseline_model.py` |
| 2 | `tests/test_baseline_preparation.py` |
| 2 | `tests/test_binance_client.py` |
| 2 | `tests/test_binance_collector.py` |
| 2 | `tests/test_data_validation.py` |
| 2 | `tests/test_database_foundation.py` |
| 2 | `tests/test_dataset_builder.py` |
| 2 | `tests/test_experiment_runner.py` |
| 2 | `tests/test_experiment_script.py` |
| 2 | `tests/test_feature_engineering.py` |
| 2 | `tests/test_full_relational_model.py` |
| 2 | `tests/test_live_market.py` |
| 2 | `tests/test_market_pipeline.py` |
| 2 | `tests/test_multitask_model.py` |
| 2 | `tests/test_paired_dataset.py` |
| 2 | `tests/test_pairwise_features.py` |
| 2 | `tests/test_pairwise_multitask.py` |
| 2 | `tests/test_prediction_api.py` |
| 2 | `tests/test_real_data_pipeline.py` |
| 2 | `tests/test_relational_attention.py` |
| 2 | `tests/test_robust_evaluation.py` |
| 2 | `tests/test_rolling_correlation.py` |
| 2 | `tests/test_single_task_training.py` |
| 2 | `tests/test_targets_and_sequences.py` |
| 2 | `tests/test_training_metrics.py` |

## Important interpretation

- Rating 1 model artifacts are the runtime model types; matching depends on target, partner and horizon. Rating 2 artifacts can be needed for reproducibility or retraining; do not delete them merely because they are not loaded on every page.
- User-authored reports, test data, older experiments, prototypes and documentation are rated 2. They may be unnecessary for a narrow demo but can be valuable for the final-year project and are not marked for deletion.
- This audit does not verify every generated dependency file, external database object, or an absent/deleted file. Re-run after adding, moving or deleting content.

