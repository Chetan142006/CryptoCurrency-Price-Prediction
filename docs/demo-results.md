# Example holdout results

BTC target, ETH partner, 1-hour horizon; 1,313 samples, origins beginning
2026-10-11 20:00 UTC through last label 2026-12-05 13:00 UTC. The figures
below come from the locally generated `results/evaluation/20261206T032650863450Z/complete_evaluation.json`.
Return and volatility MAE are decimal fractions; lower is better.

| Model | Direction accuracy | Balanced accuracy | Return MAE | Volatility MAE |
| --- | ---: | ---: | ---: | ---: |
| Persistence / zero return | 54.68% | 50.00% | 0.003692 | 0.002849 |
| Single coin | 51.26% | 51.56% | 0.003697 | 0.002668 |
| Pair without relationships | 51.87% | 50.46% | 0.003709 | 0.002646 |
| Pair with relationships | 48.06% | 48.76% | 0.003723 | 0.002622 |
| Gradient boosting | 51.10% | 51.15% | 0.003798 | 0.002640 |

The persistence baseline predicts zero return, down direction and the training
mean volatility. This single pair/horizon comparison does not establish that
one model is generally superior. One year and one seed were evaluated; no
statistical significance or future-performance guarantee is implied.
