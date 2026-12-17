# Actual evaluation results

All values below were computed by evaluate.py. Each of 48 unseen paths is replayed from the same camera position. Baseline has 48 episodes; RL has 144 (48 paths for each of three independently trained agents).

| Pattern | Controller | Error px | Success % | Loss % | Movements | Reward |
|---|---|---:|---:|---:|---:|---:|
| slow | Baseline | 93.01 | 32.08 | 0.45 | 76.8 | 340.68 |
| slow | RL | 119.30 | 10.31 | 3.23 | 182.9 | 207.75 |
| fast | Baseline | 106.64 | 32.62 | 7.05 | 194.9 | 231.51 |
| fast | RL | 131.96 | 7.19 | 7.26 | 260.2 | 118.10 |
| circular | Baseline | 46.02 | 45.68 | 0.00 | 236.1 | 468.79 |
| circular | RL | 93.12 | 9.91 | 1.84 | 326.6 | 272.41 |
| random | Baseline | 85.38 | 38.98 | 2.90 | 123.4 | 336.75 |
| random | RL | 124.04 | 13.93 | 6.44 | 231.6 | 174.55 |
| all | Baseline | 82.76 | 37.34 | 2.60 | 157.8 | 344.43 |
| all | RL | 117.10 | 10.33 | 4.69 | 250.3 | 193.20 |

## Variation between independent RL training runs

| Training seed | Error px | Success % | Loss % | Reward |
|---|---:|---:|---:|---:|
| 42 | 115.93 | 8.62 | 3.72 | 200.00 |
| 123 | 118.97 | 6.84 | 5.20 | 173.09 |
| 456 | 116.41 | 15.54 | 5.16 | 206.52 |

Baseline achieved lower average tracking error in this experiment. This is a finite simulation experiment, not proof of general superiority. RL results depend on discretization, exploration, training budget and seed. Training curves contain exploration and cannot directly establish test performance.

Error includes lost frames using simulator ground truth. Success requires both detection and error <= 40 px; loss means no HSV detection. These rates are not complements. Camera movements count actual position changes; attempted commands are also saved. The camera centre is bounded to x=200..600 and y=150..450, so targets near world edges cannot be perfectly centred even when visible. Reward uses the same formula for both controllers. Standard deviations in the CSV and graph describe episode variation; RL episodes sharing a path are correlated, so these are not confidence intervals.
