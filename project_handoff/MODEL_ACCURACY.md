# Model accuracy: current status and next steps

The saved one-hour BTC/ETH holdout has 1,313 samples. Persistence direction
accuracy was 54.68% (balanced accuracy 50.00%); single-coin LSTM was 51.26%
(51.56% balanced); pair with relationship features was 48.06% (48.76%
balanced). These are historical comparisons, not live accuracy or financial
advice. A majority-direction baseline can look strong on imbalanced data.

The project outputs several targets: return, price, direction and volatility.
Direction accuracy is only one metric. Compare direction balanced accuracy and
F1 as well as return and volatility MAE against baselines on matching samples.

`accuracy_experiment.py` evaluates fixed, simple direction classifiers on
the chronological validation split only, with preprocessing fitted on training
data. It does not modify production models or evaluate the final test split.
Its validation result is exploratory and cannot establish generalization.

## Exploratory run on the current local data

For BTC target, ETH partner and 1-hour direction, the latest run compared
candidate classifiers using only the target coin's latest feature vector.
The full chronological validation segment contained 1,315 samples:

| Candidate | Accuracy | Balanced accuracy |
| --- | ---: | ---: |
| Training-majority baseline | 48.82% | 50.00% |
| Logistic regression | 52.09% | 52.33% |
| Class-balanced logistic regression | 52.55% | 52.70% |
| Histogram gradient boosting | 51.94% | 52.19% |

Class-balanced logistic accuracy across three expanding-prefix validation
windows was 50.57%, 52.38% and 52.54%; majority baselines on the same windows
were 48.04%, 50.58% and 49.09%. These windows can overlap, are from one data
snapshot, and are not independent evidence. The exact dates, sample counts and
metrics are in `experiments/validation_20261206T043927153402Z.json`.

This experiment compares **direction classifiers**, not the full multi-task
production models. It does not show that the production model improved. The
current production checkpoints and inference path remain unchanged.

For a trustworthy improvement:

1. Freeze a reproducible dataset snapshot with UTC time bounds and data quality checks.
2. Compare fixed candidates on multiple chronological validation windows.
3. Choose a candidate and thresholds using validation only; document all trials.
4. Evaluate once on a genuinely untouched later test period and compare the same
   timestamps with persistence and existing models.
5. Report changes in all tasks and across pairs and horizons; retain the previous
   model unless the new model is demonstrably better and operationally compatible.

Existing holdout results have already been inspected, so they cannot serve as a
fully untouched final test for a new model-selection exercise.
