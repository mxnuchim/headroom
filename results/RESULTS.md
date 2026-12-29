# Results

Written by `headroom report` from `metrics.json`. RMSE is the typical error in cycles. Lower is better for RMSE and score. Unless stated, lives are limited to 125 cycles.

## Final test (NASA's own test units, scored once)

**The LSTM did not beat gradient boosting on FD001**: RMSE difference +2.0 cycles (95% range +0.5 to +3.7; clear of zero).

**The LSTM did not beat gradient boosting on FD002**: RMSE difference +0.7 cycles (95% range -0.2 to +1.5; the range includes zero, so this gap could be chance).

### FD001, one operating condition

| Model | RMSE (95% range) | C-MAPSS score | Late | RMSE, no 125 limit | Truth inside 90% range |
|---|---:|---:|---:|---:|---:|
| Average life minus age | 36.1 (30.2 to 42.2) | 21,032 | 54% | 40.2 | 96% |
| Linear regression | 18.3 (15.7 to 20.6) | 587 | 55% | 19.6 | 94% |
| **Gradient boosting** | 11.7 (9.7 to 13.8) | 199 | 54% | 13.0 | 96% |
| LSTM (average of 3 seeds) | 13.7 (11.2 to 16.3) | 365 | 57% | 14.8 | 98% |

### FD002, six operating conditions, sensors corrected for condition

| Model | RMSE (95% range) | C-MAPSS score | Late | RMSE, no 125 limit | Truth inside 90% range |
|---|---:|---:|---:|---:|---:|
| Average life minus age | 34.2 (31.1 to 37.3) | 21,565 | 43% | 41.6 | 93% |
| Linear regression | 18.0 (16.7 to 19.4) | 1,478 | 48% | 30.3 | 94% |
| **Gradient boosting** | 13.0 (11.6 to 14.4) | 767 | 44% | 25.7 | 93% |
| LSTM (average of 3 seeds) | 13.7 (12.2 to 15.2) | 932 | 47% | 26.6 | 93% |

![Estimates and ranges for each test unit](test_predictions.png)

## Validation (used to choose models and settings)

Five groups of whole units; each unit is predicted by a model that never saw it.

**The LSTM did not beat gradient boosting on FD001 validation**: RMSE difference +1.5 cycles (95% range +0.3 to +2.8; clear of zero).

| Model | RMSE (95% range) | C-MAPSS score | Late | RMSE, no 125 limit |
|---|---:|---:|---:|---:|
| Average life minus age | 32.7 (28.3 to 37.1) | 56,469 | 48% | 44.1 |
| Linear regression | 19.1 (17.5 to 20.6) | 3,553 | 51% | 38.0 |
| **Gradient boosting** | 12.8 (11.5 to 14.1) | 1,481 | 48% | 33.2 |
| LSTM (average of 3 seeds) | 14.4 (12.8 to 15.9) | 1,794 | 46% | 34.9 |

Single LSTM runs differ by random seed: RMSE 15.2, 15.9, 14.6.

**Does unit age do the work?** Without age, RMSE moves from 19.1 to 19.5 (linear regression) and from 12.8 to 13.9 (gradient boosting).

## What breaks on FD002

FD002 units switch between six operating conditions. Sensors move with the condition far more than they move with wear, so the wear signal is hidden until each condition is scaled separately.

| Model | Trained on FD001, used on FD002 | Retrained, unchanged | Retrained, corrected |
|---|---:|---:|---:|
| Average life minus age | 31.0 | 31.1 | 31.1 |
| Linear regression | 90.9 | 22.5 | 20.0 |
| Gradient boosting | 32.5 | 18.5 | 14.7 |
| LSTM (average of 3 seeds) | 32.8 | 16.2 | 15.5 |

![FD002 error before and after correction](fd002.png)

## What the estimates are worth

Relative cost per 1,000 cycles in service on FD001 units, where one planned job costs 1. A job needs 20 cycles' notice and can only happen every 14 cycles. The costs are illustrative, not industry figures.

| Rule | Failure costs 3x | Failure costs 5x | Failure costs 10x | Failure costs 20x | Failures | Life used |
|---|---:|---:|---:|---:|---:|---:|
| Run to failure | 14.5 | 24.2 | 48.5 | 96.9 | 100 | 100% |
| Replace at a fixed age | 8.0 | 8.4 | 7.9 | 7.9 | 0 to 8 | 64% to 74% |
| Act on the estimate | 6.8 | 8.5 | 12.8 | 21.4 | 17 | 96% |
| Act on the low end of the range | 5.6 | 5.6 | 5.6 | 5.6 | 0 | 87% |
| Perfect foresight | 5.0 | 5.0 | 5.0 | 5.0 | 0 | 96% |

## Error analysis: gradient boosting on the test units

Late means the unit fails before the estimate says. A plus sign means the true life is above 125.

### FD001

54 of 100 test units were predicted late. Among the ten worst, 6 were late and 4 early. The five costliest units make up 33% of the score.

| Unit | True cycles left | Estimated | Likely range | Error |
|---:|---:|---:|---:|---|
| 45 | 114 | 74 | 55 to 96 | 40 early |
| 3 | 69 | 36 | 26 to 46 | 33 early |
| 93 | 85 | 56 | 38 to 79 | 29 early |
| 67 | 77 | 103 | 70 to 125 | 26 late |
| 50 | 79 | 104 | 71 to 125 | 25 late |
| 74 | 125+ | 101 | 68 to 125 | 24 early |
| 2 | 98 | 122 | 89 to 125 | 24 late |
| 15 | 83 | 103 | 70 to 125 | 20 late |
| 29 | 90 | 110 | 77 to 125 | 20 late |
| 7 | 91 | 110 | 77 to 125 | 19 late |

| True cycles left | Units | RMSE | Average error | Late |
|---|---:|---:|---:|---:|
| 0 to 25 | 19 | 4.6 | +0.8 | 47% |
| 25 to 50 | 11 | 4.6 | +1.1 | 64% |
| 50 to 75 | 13 | 14.3 | +5.3 | 77% |
| 75 to 100 | 23 | 14.5 | +7.4 | 70% |
| 100 to 125 | 34 | 12.9 | -3.7 | 35% |

### FD002

113 of 259 test units were predicted late. Among the ten worst, 8 were late and 2 early. The five costliest units make up 32% of the score.

| Unit | True cycles left | Estimated | Likely range | Error |
|---:|---:|---:|---:|---|
| 121 | 67 | 111 | 76 to 125 | 44 late |
| 229 | 61 | 101 | 66 to 125 | 40 late |
| 12 | 73 | 113 | 78 to 125 | 40 late |
| 217 | 86 | 119 | 85 to 125 | 33 late |
| 4 | 110 | 77 | 52 to 98 | 33 early |
| 156 | 83 | 115 | 80 to 125 | 32 late |
| 2 | 79 | 111 | 76 to 125 | 32 late |
| 10 | 79 | 110 | 76 to 125 | 31 late |
| 226 | 108 | 77 | 52 to 99 | 31 early |
| 95 | 73 | 103 | 68 to 125 | 30 late |

| True cycles left | Units | RMSE | Average error | Late |
|---|---:|---:|---:|---:|
| 0 to 25 | 58 | 3.6 | +0.2 | 53% |
| 25 to 50 | 29 | 8.5 | -0.1 | 52% |
| 50 to 75 | 31 | 18.4 | +11.6 | 84% |
| 75 to 100 | 48 | 17.6 | +4.9 | 50% |
| 100 to 125 | 93 | 13.0 | -7.6 | 18% |

## A real compressor (MetroPT-3)

Six months of readings from one metro train air compressor, with four reported air leaks. The first rule was written down before the data was downloaded; the other two were written down after seeing the first result and run once each (DECISIONS.md, D-024 to D-027).

| Rule | Leaks warned of in the 7 days before | Same alarms at random times | Chance of doing as well by luck | Hours in alarm | False alarms a month |
|---|---:|---:|---:|---:|---:|
| Healthy pattern learned once (rule fixed before seeing data) | 4 of 4 | 4.0 of 4 | 100% | 80% | 2.0 |
| Healthy pattern relearned daily (exploratory) | 4 of 4 | 2.9 of 4 | 35% | 11% | 3.3 |
| Time under load (exploratory) | 4 of 4 | 4.0 of 4 | 100% | 80% | 1.7 |

The first rule is not useful: its alarm was on 80% of the time, because the machine drifted away from its February pattern. Relearning the healthy pattern daily cuts that to 11%. Four failures are too few to show that it beats luck.

![Distance from healthy running over time](compressor.png)
